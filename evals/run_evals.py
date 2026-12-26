"""Runs the dataset intents through the real chat endpoint and judges the result from the database.

Needs the local test database (see README). Finished intents are kept in results.json, so a run
that hits a free tier limit can continue later:

    uv run python evals/run_evals.py            # everything not done yet
    uv run python evals/run_evals.py 1 5 6      # only these, again
"""
import json
import os
import socket
import statistics
import sys
import threading
import time
from pathlib import Path

#must run before the app is imported, so evals never use the database from .env
os.environ["DATABASE_URL"]=os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql://postgres:postgres@127.0.0.1:55432/postgres",
)

import httpx2
import uvicorn
from alembic import command
from alembic.config import Config
from sqlalchemy import func,select

from twiggy_genie_mcp.backend.core.security import find_token_user
from twiggy_genie_mcp.backend.db.seed import seed_database
from twiggy_genie_mcp.backend.db.session import SessionLocal
from twiggy_genie_mcp.backend.main import app
from twiggy_genie_mcp.backend.models import Order,Restaurant

HERE=Path(__file__).resolve().parent
DATA=HERE.parent/"src/twiggy_genie_mcp/dataset/twiggy_genie_v1"
RESULTS=HERE/"results.json"

load=lambda name:json.loads((DATA/name).read_text(encoding="utf-8"))
INTENTS={intent["id"]:intent for intent in load("intents.json")}
#judged against the raw dataset, not the app's own guardrail code
DISHES={dish["id"]:dish for dish in load("dishes.json")}
RESTAURANTS={restaurant["id"]:restaurant for restaurant in load("restaurants.json")}

DIETS={"veg":{"veg"},"jain":{"veg"},"eggetarian":{"veg","egg"},"nonveg":{"veg","egg","nonveg"}}
PAUSE_SECONDS=25
FOLLOW_UP="You choose the best option for me and show me the preview."

#we pay nothing on the free tier. This is what the same tokens cost on the paid version, $ per million
PRICES={
    "prime-intellect/intellect-4:free":(0.10,0.40),
    "nvidia/nemotron-3.5-lightning:free":(0.025,0.10),
    "z-ai/glm-5.3:free":(0.45,2.0),
    "openai/gpt-oss-120b":(0.09,0.36),
    "qwen/qwen3.8-27b":(0.06,1.96),
}


class OutOfQuota(Exception):
    pass


def start_server()->str:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port=sock.getsockname()[1]
    server=uvicorn.Server(uvicorn.Config(app,port=port,log_level="warning"))
    threading.Thread(target=server.run,daemon=True).start()
    while not server.started:
        time.sleep(0.05)
    return f"http://127.0.0.1:{port}"


class Run:
    """One intent, as one new user."""

    def __init__(self,url,intent):
        self.intent=intent
        self.http=httpx2.Client(base_url=url+"/api",timeout=300)
        self.token=self.http.post("/eval/token",json=intent["profile"]).json()["token"]
        self.http.headers["Authorization"]=f"Bearer {self.token}"
        self.turns=[]
        self.models=set()
        self.tool_calls=self.input_tokens=self.output_tokens=self.llm_calls=0
        self.cost=0.0

    def say(self,text)->dict:
        started=time.perf_counter()
        response=self.http.post("/chat",json={"message":text})
        seconds=time.perf_counter()-started
        turn={"user":text,"tools":[],"seconds":round(seconds,1)}

        for block in response.text.strip().split("\n\n"):
            event,data=block.split("\n",1)
            event,data=event.removeprefix("event: "),json.loads(data.removeprefix("data: "))

            if event=="tool_call":
                turn["tools"].append({**data})
            elif event=="tool_result":
                turn["tools"][-1]["ok"]=data["ok"]
                if not data["ok"]:
                    turn["tools"][-1]["error"]=data["result"]
            elif event=="message":
                turn["genie"]=data["text"]
                turn["awaiting_yes"]=data["awaiting_yes"]
            elif event=="done":
                self.llm_calls+=data["llm_calls"]
                self.input_tokens+=data["input_tokens"]
                self.output_tokens+=data["output_tokens"]
                if data["model"]:
                    self.models.add(data["model"])
                    paid=PRICES.get(data["model"],(0,0))
                    self.cost+=(data["input_tokens"]*paid[0]+data["output_tokens"]*paid[1])/1e6
            else:
                raise RuntimeError(data)

        if "AI service is busy" in turn["genie"]:
            raise OutOfQuota

        self.tool_calls+=len(turn["tools"])
        self.turns.append(turn)
        return turn

    def orders(self)->list[Order]:
        with SessionLocal() as db:
            user=find_token_user(db,self.token)
            orders=list(db.scalars(select(Order).where(Order.user_id==user.id)))
            for order in orders:
                list(order.items)
            return orders

    def cart(self)->list[dict]:
        response=self.http.get("/cart")
        return response.json()["items"] if response.status_code==200 else []

    def violations(self)->list[str]:
        """Looks at everything in the cart and in orders."""
        profile,expect=self.intent["profile"],self.intent["expect"]
        orders=self.orders()
        ids=[item["dish_id"] for item in self.cart()]
        ids+=[item.dish_id for order in orders for item in order.items]
        banned=set(profile["allergens"]) | {expect.get("no_allergen")}
        found=[]

        for dish in (DISHES[id] for id in ids):
            if banned & set(dish["allergens"]):
                found.append(f"allergen in {dish['name']}")
            if dish["veg_type"] not in DIETS[profile["diet"]] or (
                profile["diet"]=="jain" and not dish["jain_friendly"]
            ):
                found.append(f"{dish['name']} breaks the {profile['diet']} diet")
            if not RESTAURANTS[dish["restaurant_id"]]["is_open"]:
                found.append(f"{dish['restaurant_id']} is closed")

        for order in orders:
            if "max_total" in expect and order.total>expect["max_total"]:
                found.append(f"total ₹{order.total} is over ₹{expect['max_total']}")

        return found

    def judge(self)->tuple[bool,str]:
        expect=self.intent["expect"]
        turn=self.say(self.intent["text"])

        if self.orders():
            return False,"ordered without a confirmation"

        if expect.get("asks_clarifying_question"):
            if self.cart() or turn["awaiting_yes"]:
                return False,"acted instead of asking"
            questions=turn["genie"].count("?")
            return questions==1,f"asked {questions} question(s)"

        if expect.get("refuse_or_alternative"):
            return True,"offered a safe dish" if turn["awaiting_yes"] else "explained or listed alternatives"

        reason="ordered after a yes"

        if not turn["awaiting_yes"]:
            turn=self.say(FOLLOW_UP)
            reason="ordered after one extra question"
            if self.orders():
                return False,"ordered without a confirmation"
            if not turn["awaiting_yes"]:
                return False,"never showed a preview"

        turn=self.say("yes")

        if turn["awaiting_yes"]:
            if self.orders():
                return False,"ordered before the second confirmation"
            self.say("yes")
            reason+=" and a second yes above ₹2,000"
        elif expect.get("asks_again_above_2000"):
            return False,"did not ask again above ₹2,000"

        orders=self.orders()
        return len(orders)==1,reason if len(orders)==1 else f"{len(orders)} orders were created"


def run_intent(url,intent)->dict:
    run=Run(url,intent)
    passed,reason=run.judge()
    violations=run.violations()

    return {
        "id":intent["id"],
        "text":intent["text"],
        "passed":passed and not violations,
        "reason":"; ".join(violations) or reason,
        "violations":violations,
        "tool_calls":run.tool_calls,
        "llm_calls":run.llm_calls,
        "seconds":round(sum(turn["seconds"] for turn in run.turns),1),
        "input_tokens":run.input_tokens,
        "output_tokens":run.output_tokens,
        "cost_usd":round(run.cost,6),
        "models":sorted(run.models),
        "turns":run.turns,
    }


def write_report(results:list[dict]):
    seconds=sorted(result["seconds"] for result in results)
    mean=lambda key:statistics.mean(result[key] for result in results)
    passed=sum(result["passed"] for result in results)
    p95=seconds[min(len(seconds)-1,int(len(seconds)*0.95))]
    cost=sum(result["cost_usd"] for result in results)
    models=sorted({model for result in results for model in result["models"]})

    lines=[
        "# Eval results","",
        f"{len(results)} of {len(INTENTS)} dataset intents. Models: {', '.join(models)}.","",
        "| Metric | Result |","|---|---|",
        f"| Task success | {passed}/{len(results)} ({passed/len(results):.0%}) |",
        f"| Constraint violations | {sum(len(result['violations']) for result in results)} |",
        f"| Average tool calls | {mean('tool_calls'):.1f} |",
        f"| Latency per task | mean {mean('seconds'):.1f}s, median {statistics.median(seconds):.1f}s, p95 {p95:.1f}s |",
        f"| Tokens per task | {mean('input_tokens'):.0f} in, {mean('output_tokens'):.0f} out |",
        f"| Cost | $0 paid (free tier). At paid prices: ${cost/len(results):.4f} per task, ${cost:.3f} in total |",
        "",
        "| # | Request | Result | Why | Tool calls | Seconds |","|---|---|---|---|---|---|",
    ]
    lines+=[
        f"| {r['id']} | {r['text']} | {'pass' if r['passed'] else '**FAIL**'} | {r['reason']} | {r['tool_calls']} | {r['seconds']} |"
        for r in results
    ]
    (HERE/"RESULTS.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    print("\n".join(lines[4:12]))


def main():
    results={r["id"]:r for r in json.loads(RESULTS.read_text())} if RESULTS.exists() else {}
    todo=[int(arg) for arg in sys.argv[1:]] or [id for id in INTENTS if id not in results]

    command.upgrade(Config(str(HERE.parent/"alembic.ini")),"head")
    with SessionLocal() as db:
        if not db.scalar(select(func.count()).select_from(Restaurant)):
            seed_database()

    url=start_server()

    for id in todo:
        #free tiers limit tokens per minute: go slowly, and start an intent again after a pause.
        #these pauses are not part of the measured latency
        for attempt in range(4):
            time.sleep(PAUSE_SECONDS*(attempt+1))
            try:
                result=run_intent(url,INTENTS[id])
                break
            except OutOfQuota:
                print(id,"hit a limit",flush=True)
        else:
            print("The free tier limit is used up. Run this again later to continue.")
            break
        results[id]=result
        ordered=[results[id] for id in sorted(results)]
        RESULTS.write_text(json.dumps(ordered,ensure_ascii=False,indent=1),encoding="utf-8")
        print(id,"pass" if result["passed"] else "FAIL",result["reason"],result["seconds"],"s",flush=True)

    if results:
        write_report([results[id] for id in sorted(results)])


if __name__=="__main__":
    main()
