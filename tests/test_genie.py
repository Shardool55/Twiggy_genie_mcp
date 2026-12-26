import json
import re
from uuid import uuid4

import httpx2
import pytest

from twiggy_genie_mcp.backend.agent import genie
from twiggy_genie_mcp.backend.agent.confirm import is_yes
from twiggy_genie_mcp.backend.agent.llm import LLMUnavailable
from twiggy_genie_mcp.backend.agent.price_limit import price_limit
from twiggy_genie_mcp.backend.models import Order


@pytest.mark.parametrize("text",["yes","Yes!","ok, go ahead","haan ji","yes please","place the order","हाँ"])
def test_yes(text):
    assert is_yes(text)


@pytest.mark.parametrize("text",[
    "yes but make it two","no","please","ok what about dessert?","don't place it",
    "is it ok for jains?","not sure","yes?","",
])
def test_not_yes(text):
    assert not is_yes(text)


def use(tool,**arguments):
    return {"content":"","tool_calls":[
        {"id":uuid4().hex,"function":{"name":tool,"arguments":json.dumps(arguments)}}
    ]}


@pytest.fixture
def chat(url,monkeypatch):
    """chat(shopper, text, *model replies) -> list of (event, data)."""
    seen=[]

    def send(shopper,text,*replies):
        script=iter(replies)

        async def fake_llm(messages,tools):
            seen.append((json.loads(json.dumps(messages)),tools))
            reply=next(script)
            if isinstance(reply,Exception):
                raise reply
            return reply,{"model":"fake","input_tokens":1,"output_tokens":1}

        monkeypatch.setattr(genie,"ask_llm",fake_llm)
        response=httpx2.post(
            f"{url}/api/chat",json={"message":text},headers=shopper.headers,timeout=30
        )
        assert response.status_code==200
        events=[]
        for block in response.text.strip().split("\n\n"):
            event,data=block.split("\n",1)
            events.append((event.removeprefix("event: "),json.loads(data.removeprefix("data: "))))
        assert events[-1][0]=="done",events
        return events

    send.seen=seen
    return send


def said(events):
    return next(data for event,data in events if event=="message")


def order_count(db,shopper):
    db.expire_all()
    return db.query(Order).filter(Order.user_id==shopper.profile["id"]).count()


def buy(quantity=1):
    return use("add_to_cart",dish_id="D0001",quantity=quantity),use("preview_order")


def test_preview_then_yes_places_one_order(chat,shopper,db):
    s=shopper()
    message=said(chat(s,"get me D0001",*buy()))
    assert message["awaiting_yes"] and "₹343" in message["text"]
    assert order_count(db,s)==0

    #no model replies are given: code handles the yes alone
    assert "Order placed" in said(chat(s,"yes"))["text"]
    assert order_count(db,s)==1

    #a second yes has nothing to confirm, so it goes to the model
    chat(s,"yes",{"content":"What would you like?"})
    assert order_count(db,s)==1


def test_model_cannot_place_an_order(chat,shopper,db):
    s=shopper()
    events=chat(s,"just order it now",*buy())
    names={tool["function"]["name"] for tool in chat.seen[-1][1]}
    assert len(names)==7 and "place_order" not in names
    assert "confirmation_id" not in json.dumps(chat.seen[-1][0])

    real_id=next(d["result"]["confirmation_id"] for e,d in events if e=="tool_result" and d["name"]=="preview_order")
    chat(s,"hmm",use("place_order",confirmation_id=real_id),{"content":"I can't do that."})
    assert "INVALID_TOOL_CALL" in chat.seen[-1][0][-1]["content"]
    assert order_count(db,s)==0


def test_yes_only_counts_right_after_the_preview(chat,shopper,db):
    s=shopper()
    chat(s,"get me D0001",*buy())
    chat(s,"how spicy is it?",{"content":"Quite spicy. Want a drink too?"})
    chat(s,"yes",{"content":"Which drink?"})
    assert order_count(db,s)==0


def test_edit_makes_a_new_preview(chat,shopper,db):
    s=shopper()
    chat(s,"get me D0001",*buy())
    edit=use("add_to_cart",dish_id="D0001",quantity=2,mode="set")
    assert "₹686" in said(chat(s,"yes but make it two",edit,use("preview_order")))["text"]
    chat(s,"yes")
    assert float(db.query(Order).filter(Order.user_id==s.profile["id"]).one().total)==686


def test_high_value_needs_two_yeses(chat,shopper,db):
    s=shopper()
    chat(s,"six of D0001",*buy(6))
    assert "above ₹2,000" in said(chat(s,"yes"))["text"]
    assert order_count(db,s)==0
    chat(s,"yes")
    assert order_count(db,s)==1


def test_cart_changed_elsewhere_is_not_ordered(chat,shopper,db):
    s=shopper()
    chat(s,"get me D0001",*buy())
    s.add("D0005")
    message=said(chat(s,"yes",use("preview_order")))
    assert "CART_CHANGED" in chat.seen[-1][0][-1]["content"]
    assert message["awaiting_yes"] and order_count(db,s)==0


def test_bad_tool_arguments_and_busy_model(chat,shopper):
    s=shopper()
    bad=use("get_menu"); bad["tool_calls"][0]["function"]["arguments"]="{oops"
    assert said(chat(s,"menu",bad,LLMUnavailable()))["text"].startswith("Sorry")
    assert said(chat(s,"hello",{"content":"Hi"}))["text"]=="Hi"

    history=s.call("GET","/chat").json()["messages"]
    assert [m["role"] for m in history]==["user","assistant"]*2
    s.call("DELETE","/chat")
    assert s.call("GET","/chat").json()["messages"]==[]


def test_search_is_taken_away_after_two(chat,shopper):
    chat(shopper(),"pizza",use("search_restaurants"),use("search_restaurants"),{"content":"Nothing found"})
    has_search=["search_restaurants" in json.dumps(tools) for _,tools in chat.seen]
    assert has_search==[True,True,False]


@pytest.mark.parametrize("texts,limit",[
    (["order something spicy under 300 that arrives in 30 minutes"],300),
    (["dinner under ₹1,500"],1500),
    (["lunch within 30 minutes"],None),
    (["a dessert under 150","you choose"],150),
    (["a dessert under 150","ok, up to 200"],200),
    (["a dessert under 150","any price is fine"],None),
])
def test_price_limit(texts,limit):
    assert price_limit([{"role":"user","content":text} for text in texts])==limit


def test_model_cannot_raise_the_price_limit(chat,shopper):
    s=shopper()
    chat(s,"dessert under 150",use("search_restaurants"),{"content":"Nothing. Up to ₹200?"})
    events=chat(s,"you choose",use("search_restaurants",max_price=200),*buy())
    assert next(d for e,d in events if e=="tool_call")["arguments"]["max_price"]==150
    assert "above the ₹150 limit" in said(events)["text"]


def test_chat_needs_a_login(api):
    assert api.post("/api/chat",json={"message":"hi"}).status_code==401
    assert api.post("/api/chat",json={"message":"hi"},headers={"Authorization":"Bearer x"}).status_code==401


def test_memory_is_cut_at_a_user_message():
    turn=[{"role":"user"},{"role":"assistant"},{"role":"tool"},{"role":"assistant"}]
    kept=genie.recent(turn*10)
    assert kept[0]["role"]=="user" and len(kept)==4*genie.MAX_REMEMBERED_TURNS


def test_chat_page(api):
    assert "Twiggy Genie" in api.get("/").text
    assert api.head("/").status_code==200


def test_chat_page_files_are_served(api):
    files=set(re.findall(r'/static/[\w.-]+',api.get("/").text))
    assert len(files)==6
    for file in files:
        assert api.get(file).status_code==200,file
