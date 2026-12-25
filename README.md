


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



Getting a test token

```bash
curl -X POST http://127.0.0.1:8000/api/eval/token \
  -H "Content-Type: application/json" \
  -d '{"diet": "veg", "allergens": ["peanut"], "city": "Pune", "budget": 500}'
```

Every call creates a new user. The token works for 7 days.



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