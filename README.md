


Functionality drawbacks

    Currently only lets user add dishes from one restaurant only




AI Usage declaration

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



Getting a test token

```bash
curl -X POST http://127.0.0.1:8000/api/eval/token \
  -H "Content-Type: application/json" \
  -d '{"diet": "veg", "allergens": ["peanut"], "city": "Pune", "budget": 500}'
```

Every call creates a new user. The token works for 7 days.



Connecting an MCP client

The server is at `/mcp` (Streamable HTTP) and needs the token from above as a bearer token. For Claude Code:

```bash
claude mcp add --transport http twiggy http://127.0.0.1:8000/mcp \
  --header "Authorization: Bearer YOUR_TOKEN"
```



Running the tests

The tests use their own local Postgres and never touch the database in `.env`.

```bash
docker run -d --rm --name twiggy_test_db -e POSTGRES_PASSWORD=postgres -p 127.0.0.1:55432:5432 postgres:18-alpine
uv run pytest -q
docker stop twiggy_test_db
```


Drawbacks

changing decimal to float
changing base functions because mcp cant use Fastapi's Depends