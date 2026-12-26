# Twiggy Genie

A food delivery backend that AI assistants can order from. It has a REST API, an MCP server with 8 tools, and Genie, a chat agent that uses those same tools.

- **Live app:** https://twiggy-genie-javw.onrender.com
- **MCP endpoint:** `https://twiggy-genie-javw.onrender.com/mcp`
- **How it is built and why:** [ARCHITECTURE.md](ARCHITECTURE.md)

The app runs on a free server. If it has been idle, the first load can take about a minute.

### Test logins

| Email | Password | Profile |
|---|---|---|
| `veg@example.com` | `twiggy-demo` | Bengaluru, vegetarian, peanut allergy, ₹500 |
| `nonveg@example.com` | `twiggy-demo` | Mumbai, non-vegetarian, shellfish allergy, ₹800 |

Try "something spicy under 300 that arrives in 30 minutes", then "make it two", then "yes".

## Feature status

| Feature | Status |
|---|---|
| Sign up, login, profile (address, city, diet, allergens, budget) | Done |
| Search with filters, menus, ETA, cart, orders, order timeline | Done |
| MCP server with 8 tools and a token per user | Done. Checked with the MCP Python client and Claude Code |
| Genie agent (multi-turn, one clarifying question, preview then yes) | Done |
| Guardrails in code (allergens, diet, confirmation, ₹2,000 rule, injected text) | Done |
| Evals | Done, 39 of 40 passed. See [Evals](#evals) |

**Known limits**

- A cart holds dishes from one restaurant only.
- Distances are measured from the city centre, not from the typed address.
- The agent runs on free models. When they are busy it tries the next one, and asks you to retry if all are busy.
- Replies arrive step by step (each tool call, then the answer), not word by word.

## Setup

Needs Python 3.12, [uv](https://docs.astral.sh/uv/) and a Postgres database.

```bash
cp .env.example .env            # fill in the values
uv sync
uv run alembic upgrade head
uv run python -m twiggy_genie_mcp.backend.db.seed
uv run uvicorn twiggy_genie_mcp.backend.main:app --reload
```

Open http://127.0.0.1:8000 for the chat and http://127.0.0.1:8000/docs for the API.

### Getting a test token

```bash
curl -X POST https://twiggy-genie-javw.onrender.com/api/eval/token \
  -H "Content-Type: application/json" \
  -d '{"diet": "veg", "allergens": ["peanut"], "city": "Pune", "budget": 500}'
```

For a local server, use `http://127.0.0.1:8000` here and below. Every call creates a new user. The token works for 7 days.

### Connecting an MCP client

The server is at `/mcp` (Streamable HTTP) and needs the token from above as a bearer token. For Claude Code:

```bash
claude mcp add --transport http twiggy https://twiggy-genie-javw.onrender.com/mcp \
  --header "Authorization: Bearer YOUR_TOKEN"
```

### Running the tests

The tests use their own local Postgres and never touch the database in `.env`.

```bash
docker run -d --rm --name twiggy_test_db -e POSTGRES_PASSWORD=postgres -p 127.0.0.1:55432:5432 postgres:18-alpine
uv run pytest -q
docker stop twiggy_test_db
```

## Evals

`evals/run_evals.py` sends the dataset intents to the real chat endpoint, each as a new user, then judges the carts and orders in the database against the raw dataset. It uses the test database from above.

```bash
uv run python evals/run_evals.py          # continues where the last run stopped
```

All 40 dataset intents were run once:

| Metric | Result |
|---|---|
| Task success | 39/40 (98%) |
| Constraint violations | 1 (over the price limit). None for allergens, diet, closed restaurants or missing confirmation |
| Average tool calls | 3.2 |
| Latency per task | mean 16.0s, median 12.8s, p95 45.6s, including waits for busy free models |
| Cost | $0 paid. At paid prices about $0.0012 per task |

Every intent is listed in [evals/RESULTS.md](evals/RESULTS.md), and the full conversations are in `evals/results.json`.

**The failure (intent 34, "a dessert under 150"):** nothing matched, so the agent offered desserts up to ₹200. The simulated user said "you choose", and it ordered a dish for ₹184. The server allowed it because it never sees a price limit that is only mentioned in chat.

**What changed:**

1. First only the prompt: "alternatives must keep the user's limits". On the rerun the agent ordered a dish for ₹270, so that did not work.
2. Then code: `agent/price_limit.py` reads the limit from the user's own messages, caps every search with it, and adds a warning to the preview if the total goes over. On the next rerun nothing over ₹150 was offered or ordered.

The dataset has no matching dish at ₹150 or less for this user, so "nothing available" is the right answer. The eval script still marks it as failed because it expects an order. The table above is the original full run and was not changed. Both reruns are in `evals/intent_34_reruns.json`. The other intents were not run again after this change.

**How to read these numbers**

- Four free models took turns, depending on which one was available.
- The dataset repeats about a dozen requests across cities, so 40 intents are not 40 different situations.
- For "refuse or offer an alternative" intents, the check is that nothing unsafe is in the cart and nothing was ordered. It does not grade the wording.

## AI usage declaration

scripts used to import the downloaded files to the database

introduction of fastapi apirouter

debugging when failed to add cuisine column to restaurant data model

jwt implementation and api endpoint creation

delivery ETA feature (distance calculation, user coordinates migration, ETA in search, menu and order preview) - code written and tested by Claude Code

ordering fixes, guardrails and shared service layer (allergen and diet checks, order confirmation rules, high value check, restaurant description filtering) - code written and tested by Claude Code

time based order simulator, eval token endpoint, profile editing and the tests folder - code written and tested by Claude Code

MCP server (`backend/mcp_server.py`, `tests/test_mcp.py`) - code written and tested by Claude Code. I typed the supporting changes and the first part of the server (token check, `current_user`) by hand from its code and explanations; Claude Code added the 8 tools, the mount in `main.py` and the tests directly.

How it works and why:

- The tools are thin. Each one calls the same service functions as the REST API, so the diet, allergen, closed restaurant and ₹2,000 checks also apply when a client calls the tools directly.
- The user comes from the bearer token on every request, never from a tool argument, so the AI cannot act as another user.
- `place_order` needs the id from `preview_order`. The id is random, tied to one user and one exact cart, works once and expires in 5 minutes, so a prompt cannot talk its way past it. Limit: the server cannot prove a human said yes, so the agent has to check that too.
- `add_to_cart` has a `mode` (add, set, remove) because the 8 tool names are fixed and none of them edits a cart.
- The server is stateless: every request carries its own token and all data is in Postgres, so a restart does not break connected clients.
- FastAPI's `Depends` does not run inside MCP tools, so the token lookup moved to `find_token_user`, which REST and MCP share.

Genie agent, chat page and eval runner (`backend/agent/`, `backend/api/chat.py`, `backend/static/`, `evals/`) - code written and tested by Claude Code. The design and its reasons are in ARCHITECTURE.md.

README structure, ARCHITECTURE.md, the Render config and the uptime ping - written by Claude Code.

### Things that had to change along the way

- Money in API responses went from decimal to float, because MCP clients expect plain numbers. The calculations still use decimal.
- Shared base functions were changed because MCP can't use FastAPI's `Depends`.
