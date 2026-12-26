# Architecture

```mermaid
flowchart LR
    U[Browser chat page] -->|POST /api/chat, events back| G[Genie agent]
    U -->|REST| R[REST API]
    C[Claude Code, Cursor, other MCP clients] -->|bearer token| M[MCP server /mcp]
    G -->|same bearer token, in process| M
    G --> L[LLM: OpenRouter or Groq]
    M --> S[Services: search, cart, orders, guardrails, ETA]
    R --> S
    S --> D[(Postgres)]
```

Everything runs in one FastAPI app. REST and MCP only translate requests. Every rule lives in `backend/services/`, so no client can go around it.

## Data model

```mermaid
erDiagram
    users ||--o| chats : has
    users ||--o{ carts : has
    users ||--o{ orders : places
    users ||--o{ order_confirmations : gets
    restaurants ||--o{ dishes : serves
    carts ||--o{ cart_items : holds
    dishes ||--o{ cart_items : "is in"
    orders ||--o{ order_items : holds
    orders ||--o{ order_events : "goes through"
```

- `order_confirmations` stores the exact cart the user saw, when it expires and when it was used.
- `order_items` copies the dish name and price, so a later menu change does not rewrite old orders.
- `chats` holds the conversation and the preview that is waiting for a yes.

## Why the confirmation id lives in code

A prompt is a request, and a model can forget it or be talked out of it. The id is a fact in the database.

1. `preview_order` saves the cart and returns a random id. It belongs to one user, works once and expires in 5 minutes.
2. `place_order` refuses if the id is wrong, used or expired, or if the cart is different from the saved one. It checks allergens, diet and opening status again.
3. Above ₹2,000 it also needs `acknowledge_high_value`.

The server cannot know whether a human really said yes. Genie closes that gap on its side:

- The model has no `place_order` tool and never sees the id.
- Code places the order when the whole message is a yes and it comes directly after the preview. "Yes but make it two" is treated as a change.
- Above ₹2,000 the code asks a second time.
- The preview text is written by code from the saved cart, so the user agrees to the real items and total.

Other MCP clients bring their own model, so for them the "ask the user first" part depends on that client. The database checks still apply.

## How the agent decides to ask or act

It **acts** when the message names a food, cuisine, meal or limit. The profile already gives city, diet, allergens and budget, so that is enough for a sensible search. A wrong guess is cheap, because nothing is ordered before the preview and a yes.

It **asks one question** when no food is named ("something nice") or when the message changes something that does not exist ("make it two" with an empty cart).

When nothing safe matches, it says why and lists alternatives without adding one to the cart.

This decision is made by the prompt in `backend/agent/genie.py`. Safety does not depend on it.

## Guardrails

| Risk | Where it is stopped |
|---|---|
| Allergen or diet conflict | Hidden from search and menus, refused by the cart, checked again at preview and order. Dish names are checked too, in case the allergen list is incomplete |
| Instructions hidden in restaurant descriptions | Suspicious text is replaced before any client sees it. Genie's model gets no descriptions at all |
| Going over a price limit the user typed | Genie reads the limit in code, caps every search and warns in the preview. The MCP server only knows the budget from the profile, so other clients have to handle this themselves |
| Double click on order | A lock on the user's row makes cart and order actions run one at a time |
| Seeing another user's data | The user comes from the token, never from an argument |

## Trade-offs

| Choice | Gain | Cost |
|---|---|---|
| Own agent loop instead of LangGraph | About 200 lines that can be read top to bottom, with the yes check in plain sight | No ready-made extras such as graph tracing |
| Genie calls its own MCP server | Exercises the same tools as outside clients | A little more work per call than calling the services directly |
| Free models with fallbacks | Costs nothing | Slower and less predictable. Different turns may use different models |
| One HTML page served by FastAPI | One deployment, no build step | Would get hard to manage if the interface grew |
| Order status is calculated from time when it is read | No background worker, works after a restart | Status in the table is only updated when someone looks |
| ETA from the city centre | No paid maps service | Same distance for everyone in a city |
| At most 2 searches per message, limited in code | Protects the free request limit. In evals the model searched up to 6 times although the prompt said not to | A request for several different things may need a second message |
