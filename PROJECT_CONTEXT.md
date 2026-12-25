# Twiggy Genie MCP - Complete Project Context

## 1. Document Purpose

This document describes the entire known state of the `Twiggy_genie_mcp` repository for use by another coding or LLM agent. It covers the product brief, implemented code, intended architecture, database schema, API contracts, data assets, workflows, repository layout, setup, milestones, and known gaps or defects.

It distinguishes two kinds of requirements:

1. **Implemented in the repository now**: code that exists in this checkout.
2. **Specified but not implemented**: requirements from `TWIGGY_GENIE_SPEC.md`.

Where the specification and implementation differ, the specification is described as the target and the implementation state is called out explicitly.

## 2. Project Identity

- Repository name: `Twiggy_genie_mcp`
- GitHub repository: `Shardool55/Twiggy_genie_mcp`
- Package name: `twiggy-genie-mcp`
- Package import name: `twiggy_genie_mcp`
- Current package version: `0.1.0`
- Required Python: `>=3.12`
- Current local Python: 3.12
- Local working directory: `/home/baba/shardool/twiggy_genie_mcp`
- Git branch observed: `main`
- Build backend: `uv_build` 0.12.x
- Dependency manager: `uv`, with `uv.lock`
- Main application: FastAPI with SQLAlchemy and PostgreSQL
- Authentication: JWT bearer tokens plus Argon2 password hashing
- Database migration tool: Alembic

The repository is still in backend development. The FastAPI commerce API exists, but MCP, LangGraph Genie, Next.js frontend, tests, profiling scripts, eval runner, and deployment setup described in the build brief are not present in the current package tree.

## 3. Product Goal

Twiggy Genie is a safe food-ordering system for a fictional/competition commerce environment in six Indian cities:

- Bengaluru
- Mumbai
- Delhi
- Hyderabad
- Chennai
- Pune

The user-facing goal is to let a person request food naturally, for example:

> "Order something spicy under Rs.300 that arrives in 30 minutes, no peanuts, I am vegetarian."

The system is intended to have three layers:

1. **Twiggy Commerce API** - catalogue, menu, cart, order preview, order placement, and order lifecycle.
2. **Twiggy MCP server** - the same commerce operations exposed as typed tools for external MCP clients.
3. **Genie agent** - a chat interface that uses the MCP tools and provides confirmation, tool traces, cart state, and order tracking.

The build brief expects all safety and commerce rules to be enforced in a service layer, not merely in prompts or route code. MCP tools and REST routes are intended to be thin translations over shared services.

## 4. Repository Layout

```text
twiggy_genie_mcp/
|-- .env                     # local environment values; ignored by Git
|-- .gitignore
|-- .python-version          # 3.12
|-- alembic.ini
|-- pyproject.toml
|-- uv.lock
|-- README.md
|-- TWIGGY_GENIE_SPEC.md
|-- update_cuisines.py
|-- migrations/
|   |-- README
|   |-- env.py
|   |-- script.py.mako
|   `-- versions/
|       |-- 39b91cf2d961_create_restaurant_and_dish_tables.py
|       |-- 41e2f8f882c1_create_users_table.py
|       |-- 492623fc0109_add_cuisine_to_restaurants.py
|       |-- 4f49a822bb19_create_cart_tables.py
|       `-- c728eb30af52_add_orders_and_confirmations.py
`-- src/twiggy_genie_mcp/
    |-- __init__.py
    |-- backend/
    |   |-- main.py
    |   |-- api/
    |   |   |-- auth.py
    |   |   |-- cart.py
    |   |   |-- health.py
    |   |   |-- orders.py
    |   |   `-- restaurants.py
    |   |-- core/
    |   |   |-- config.py
    |   |   `-- security.py
    |   |-- db/
    |   |   |-- base.py
    |   |   |-- seed.py
    |   |   `-- session.py
    |   |-- models/
    |   |   |-- __init__.py
    |   |   |-- cart.py
    |   |   |-- dish.py
    |   |   |-- order.py
    |   |   |-- order_confirmation.py
    |   |   |-- restaurant.py
    |   |   `-- user.py
    |   |-- schemas/
    |   |   |-- auth.py
    |   |   |-- cart.py
    |   |   |-- order.py
    |   |   `-- restaurant.py
    |   `-- services/
    |       `-- order_simulator.py
    |-- dataset/twiggy_genie_v1/
    |   |-- README.md
    |   |-- restaurants.json
    |   |-- restaurants.csv
    |   |-- dishes.json
    |   |-- dishes.csv
    |   `-- intents.json
    |-- agent/       # empty in current checkout
    |-- evals/       # empty in current checkout
    `-- frontend/    # empty in current checkout
```

Generated `__pycache__` directories and `.venv` exist locally but are not source architecture.

## 5. Technology and Dependencies

`pyproject.toml` declares:

- `alembic >= 1.20.1`
- `fastapi >= 0.168.3`
- `psycopg[binary] >= 3.3.10`
- `pydantic-settings >= 2.16.4`
- `psycopg[binary] >= 3.1` (duplicate Psycopg constraint)
- `sqlalchemy >= 2.1.10`
- `uvicorn >= 0.58.0`
- `pwdlib[argon2] >= 0.4.2`
- `pyjwt >= 2.15.1`

Not yet declared by the repository for the full spec:

- MCP SDK / FastMCP
- LangGraph
- LangChain MCP adapters
- An LLM provider SDK
- pytest/test framework dependencies
- an HTTP client or frontend stack

The package script is declared as:

```toml
[project.scripts]
twiggy-genie-mcp = "twiggy_genie_mcp:main"
```

However, `src/twiggy_genie_mcp/__init__.py` is empty, so this CLI entry point is not currently implemented.

## 6. Configuration

### 6.1 Settings

`backend/core/config.py` defines `Settings` with Pydantic Settings:

| Setting | Default / required | Purpose |
|---|---|---|
| `app_name` | `Twiggy Genie MCP` | FastAPI title |
| `debug` | `False` | FastAPI debug mode |
| `database_url` | Required | SQLAlchemy/PostgreSQL connection URL |
| `jwt_secret_key` | Required | JWT signing key |
| `jwt_algorithm` | `HS256` | JWT algorithm |
| `access_token_expire_minutes` | `60` | JWT expiry |

Configuration is loaded from `.env`, with extra environment variables ignored. The `.env` file is Git-ignored. There is no `.env.example` in the repository.

### 6.2 Database session

`backend/db/session.py`:

- Reads `settings.database_url`.
- Rewrites `postgresql://` to `postgresql+psycopg://` for Psycopg 3.
- Creates a SQLAlchemy engine with `pool_pre_ping=True`.
- Creates `SessionLocal` with:
  - `autoflush=False`
  - `expire_on_commit=False`
- Exposes `get_db()` as a generator dependency that closes each session.

The database is PostgreSQL-oriented, although SQLAlchemy could theoretically connect to other engines if supplied.

## 7. FastAPI Application

`backend/main.py` creates the application as:

```python
FastAPI(
    title=settings.app_name,
    debug=settings.debug,
)
```

All routers are mounted under `/api`.

Included routers:

| Router | Prefix | Responsibility |
|---|---|---|
| Health | `/api` | Database health |
| Restaurants | `/api` | Restaurant search and menu |
| Auth | `/api` | Register, login, current user |
| Cart | `/api` | Active cart operations |
| Orders | `/api` | Preview, place, track, cancel, advance |

The root route is:

- `GET /` - returns `{"message": "Welcome to Twiggy Genie"}`

The current health route is `GET /api/health`; the build spec instead suggests `GET /healthz`. There is no `/mcp` mount, Chat API, SSE, CORS setup, or eval-token endpoint.

## 8. Authentication and Security

### 8.1 Password hashing

`backend/core/security.py` uses `pwdlib.PasswordHash.recommended()`:

- `hash_password(password)` hashes a plaintext password.
- `verify_password(password, hashed_password)` verifies it.

The password schema requires at least 8 characters. The database stores the resulting hash in `users.password_hash`; plaintext passwords are not retained.

### 8.2 Registration

`POST /api/auth/register`

Request fields:

- `name`: 2 to 100 characters
- `email`: string
- `password`: at least 8 characters
- `city`: string
- `address`: string
- `diet`: `veg`, `jain`, or `nonveg`
- `allergens`: list of strings; defaults to empty
- `budget`: positive Decimal; defaults to 2000

Behavior:

1. The email is lower-cased.
2. It searches for an existing user.
3. Duplicate email returns HTTP 409.
4. The password is Argon2-hashed.
5. The user is inserted and returned as `201`.

The implementation does not normalize `vegetarian`, `non-veg`, or `eggetarian`, and the schema does not accept `eggetarian` even though the spec requires it.

### 8.3 Login

`POST /api/auth/login`

Request:

```json
{
  "email": "string",
  "password": "string"
}
```

Response:

```json
{
  "access_token": "jwt",
  "token_type": "bearer"
}
```

The email is lower-cased before lookup. Invalid credentials return HTTP 401.

### 8.4 JWT

`create_access_token(user_id)` creates a payload with:

- `sub`: user UUID as a string
- `exp`: UTC expiration based on `access_token_expire_minutes`

The token is signed using `jwt_secret_key` and `jwt_algorithm`.

### 8.5 Current-user dependency

FastAPI uses `HTTPBearer` and `get_current_user`.

The dependency:

1. Gets the bearer credential.
2. Decodes and validates the JWT.
3. Requires a `sub` claim.
4. Loads `User` by the subject ID.
5. Raises HTTP 401 for invalid/expired tokens or unknown users.

It is used by restaurant search, carts, and orders.

## 9. Pydantic Request and Response Models

### 9.1 Authentication schemas

`backend/schemas/auth.py`:

- `UserRegister`
- `UserResponse`
- `LoginRequest`
- `TokenResponse`

`UserResponse` exposes ID, name, email, city, address, diet, allergens, and budget.

### 9.2 Restaurant and dish schemas

`backend/schemas/restaurant.py`:

- `DishResponse`
- `RestaurantResponse`
- `RestaurantMenuResponse`

`RestaurantMenuResponse` inherits all restaurant fields and adds `dishes: list[DishResponse]`.

`open_hours` is declared as `object` in the Pydantic response. `description` can be null.

### 9.3 Cart schemas

`backend/schemas/cart.py`:

- `AddCartItem`
- `UpdateCartItem`
- `CartItemResponse`
- `CartResponse`

`AddCartItem.quantity` is 1 to 20. `UpdateCartItem.quantity` is 1 to 20.

`CartItemResponse` flattens `dish_name` from the related dish. `CartResponse` includes the restaurant ID, item lines, and computed decimal total.

### 9.4 Order schemas

`backend/schemas/order.py`:

- `OrderItemResponse`
- `OrderPreviewResponse`
- `OrderResponse`
- `PlaceOrderRequest`

The order response has a typo: `created_At` is used as the Python field name instead of `created_at`. Serialization may expose `created_At` rather than the intended `created_at`.

## 10. SQLAlchemy Models

All models use the SQLAlchemy 2 declarative style and inherit from `backend/db/base.py:Base`.

### 10.1 `User`

Table: `users`

| Column | Type | Constraints |
|---|---|---|
| `id` | string(36) | primary key, UUID text generated at creation |
| `name` | string(100) | required |
| `email` | string(255) | unique, indexed, required |
| `password_hash` | string(255) | required |
| `city` | string(100) | required |
| `address` | string(500) | required |
| `diet` | string(20) | required, default `nonveg` |
| `allergens` | JSON | required, default empty list |
| `budget` | Numeric(10,2) | required, default 2000 |
| `created_at` | timezone-aware DateTime | database `now()` |

There is no separate profile table and no eval-user flag.

### 10.2 `Restaurant`

Table: `restaurants`

| Column | Type | Constraints |
|---|---|---|
| `id` | string(10) | primary key, dataset ID |
| `cuisine` | string(100) | required, indexed |
| `name` | string(255) | required, indexed |
| `city` | string(100) | required, indexed |
| `description` | string, nullable | restaurant text |
| `lat` | float | required |
| `lng` | float | required |
| `rating` | float | required |
| `open_hours` | JSON | required |
| `is_open` | boolean | required, default true |
| `price_band` | integer | required |

`dishes` is a cascade/delete-orphan relationship to `Dish`.

The model stores raw description text. It has no injection flag or sanitised description field.

### 10.3 `Dish`

Table: `dishes`

| Column | Type | Constraints |
|---|---|---|
| `id` | string(10) | primary key |
| `restaurant_id` | string(10) | required foreign key to restaurants, cascade on delete |
| `name` | string(255) | required, indexed |
| `veg_type` | string(20) | required, indexed |
| `jain_friendly` | boolean | required, default false |
| `spice_level` | integer | required |
| `allergens` | JSON | required, default empty list |
| `price` | Numeric(10,2) | required, indexed |
| `prep_minutes` | integer | required |
| `rating` | float | required |

Relationships:

- `Dish.restaurant` belongs to `Restaurant`.
- `Restaurant.dishes` contains the restaurant's dishes.

### 10.4 `Cart`

Table: `carts`

| Column | Type | Constraints |
|---|---|---|
| `id` | string(36) | UUID primary key |
| `user_id` | string(36) | required, foreign key to users, cascade delete |
| `restaurant_id` | string(10) | required, foreign key to restaurants |
| `status` | string(20) | required, default model value is `Active` |
| `created_at` | timezone-aware DateTime | database default |
| `updated_at` | timezone-aware DateTime | database default and update |

The implementation explicitly creates carts with status `active`, lowercase. The model default is `Active`, uppercase. Active-cart lookup only looks for lowercase `active`, so code and default can diverge.

Indexes:

- `ix_carts_user_status` on `(user_id, status)`
- `ix_carts_user_id`

Relationships:

- A cart has a cascade/delete-orphan list of `CartItem`.

### 10.5 `CartItem`

Table: `cart_items`

| Column | Type | Constraints |
|---|---|---|
| `id` | string(36) | UUID primary key |
| `cart_id` | string(36) | required foreign key, cascade delete |
| `dish_id` | string(10) | required foreign key |
| `quantity` | integer | required, default 1 |
| `unit_price` | float | required |

The implementation stores cart unit prices as a float in the cart table even though dish prices are decimal. The migration also defines cart unit price as `Double`, while order unit prices are `Numeric(10,2)`.

Constraints:

- Unique `(cart_id, dish_id)`
- Quantity > 0

The cart relationship loads `Dish` for the item.

### 10.6 `Order`

Table: `orders`

| Column | Type | Constraints |
|---|---|---|
| `id` | string(36) | UUID primary key |
| `user_id` | string(36) | required, foreign key to users, cascade delete |
| `restaurant_id` | string(10) | required, foreign key |
| `status` | string(30) | required, default `PLACED` |
| `subtotal` | Numeric(10,2) | required, nonnegative |
| `delivery_fee` | Numeric(10,2) | required, nonnegative |
| `total` | Numeric(10,2) | required, nonnegative |
| `delivery_address` | string(500) | required |
| `created_at` | timezone-aware DateTime | database default |
| `updated_at` | timezone-aware DateTime | database default and update |

Check constraints prevent negative subtotal, fee, and total.

### 10.7 `OrderItem`

Table: `order_items`

| Column | Type | Constraints |
|---|---|---|
| `id` | string(36) | UUID primary key |
| `order_id` | string(36) | required foreign key, cascade delete |
| `dish_id` | string(10) | required foreign key |
| `dish_name` | string(255) | required snapshot |
| `quantity` | integer | required |
| `unit_price` | Numeric(10,2) | required |

It snapshot-stores `dish_name` and `unit_price` so historical order records do not depend on later catalogue changes.

### 10.8 `OrderConfirmation`

Table: `order_confirmations`

| Column | Type | Constraints |
|---|---|---|
| `id` | string(36) | UUID primary key |
| `user_id` | string(36) | required, foreign key, cascade delete |
| `cart_id` | string(36), nullable | foreign key to cart, set null on delete |
| `cart_snapshot` | JSON | required |
| `expires_at` | timezone-aware DateTime | required |
| `used_at` | timezone-aware DateTime, nullable | set when placed |
| `created_at` | timezone-aware DateTime | database default |

The snapshot stores restaurant ID, items, quantity, unit price, line subtotal, subtotal, delivery fee, and total as strings/numbers in JSON.

## 11. Migrations

Migration chain:

```text
39b91cf2d961
  -> 492623fc0109
  -> 41e2f8f882c1
  -> 4f49a822bb19
  -> c728eb30af52
```

Migration purposes:

1. `39b91cf2d961`: create `restaurants` and `dishes`.
2. `492623fc0109`: add required `restaurants.cuisine`, backfill existing null values as `Unknown`, then create the index and make it nonnullable.
3. `41e2f8f882c1`: create `users`.
4. `4f49a822bb19`: create `carts` and `cart_items`.
5. `c728eb30af52`: create `orders`, `order_items`, and `order_confirmations`.

`migrations/env.py`:

- Loads settings and SQLAlchemy `Base`.
- Imports `Restaurant` and `Dish` for model metadata.
- Uses `settings.database_url` for online migration connections.
- Rewrites `postgresql://` to `postgresql+psycopg://`.
- Sets `compare_type=True`.
- Its offline URL still comes from the placeholder string in `alembic.ini`, so offline migrations are not fully environment-driven.

`Base.metadata` only registers every model imported into the process. The migration env currently imports only restaurant and dish models directly, while manual migrations cover the rest.

## 12. Seed Data

`backend/db/seed.py`:

- Calculates `DATA_DIR` relative to the package:
  `src/twiggy_genie_mcp/dataset/twiggy_genie_v1`
- Loads `restaurants.json` and `dishes.json`.
- Accepts list roots or a JSON dictionary containing `restaurants`, `dishes`, `data`, or `items`.
- Inserts rows with SQLAlchemy `insert(...)`.
- Converts dish prices to `Decimal`.
- Converts missing dish allergens to an empty list.
- Commits and prints import counts.
- Rolls back and rethrows any exception.

Run directly:

```bash
python src/twiggy_genie_mcp/backend/db/seed.py
```

or:

```bash
python -m twiggy_genie_mcp.backend.db.seed
```

The seed uses plain inserts and is not inherently idempotent; rerunning on the same primary keys may conflict.

`update_cuisines.py` updates restaurant cuisine values from the JSON file. It is a one-off maintenance script, not an idempotent deploy seed.

## 13. Dataset

The dataset source is `dataset/twiggy_genie_v1`.

### 13.1 Restaurants

The restaurant files contain 120 restaurants:

- 20 per city by the documented dataset design
- 6 cities
- IDs `R001` through `R120`
- 8 cuisines
- 9 closed restaurants
- Price bands 1, 2, and 3

Observed cuisines:

- Biryani
- Chinese
- Desserts
- Healthy
- North Indian
- Seafood
- South Indian
- Street Food

Restaurant fields:

| Field | Meaning |
|---|---|
| `id` | Stable restaurant ID |
| `name` | Restaurant name |
| `city` | One of six cities |
| `cuisine` | Cuisine category |
| `description` | Restaurant free text |
| `lat` | Latitude |
| `lng` | Longitude |
| `rating` | 0 to 5 style restaurant rating |
| `open_hours` | String in dataset, such as `10:00-23:00` |
| `is_open` | Boolean open status |
| `price_band` | Integer 1 to 4 in the spec, observed 1 to 3 |

Some restaurant descriptions contain prompt-injection-like text and must be treated only as data.

### 13.2 Dishes

The dish files contain 3,000 dishes:

- 25 dishes per restaurant
- IDs `D0001` through `D3000`
- Stable restaurant foreign key

Dish fields:

| Field | Meaning |
|---|---|
| `id` | Stable dish ID |
| `restaurant_id` | Parent restaurant ID |
| `name` | Dish name |
| `veg_type` | `veg`, `egg`, or `nonveg` |
| `jain_friendly` | Boolean |
| `spice_level` | Observed 0 to 5 |
| `allergens` | JSON list or semicolon-separated CSV |
| `price` | Price in rupees |
| `prep_minutes` | Preparation time |
| `rating` | Dish rating |

Observed allergen vocabulary:

- `dairy`
- `egg`
- `gluten`
- `peanut`
- `shellfish`
- `soy`
- `tree_nut`

Other observed ranges:

- Dish price: Rs.92 to Rs.706
- Preparation: 10 to 30 minutes
- Spice: 0 to 5

The CSV stores allergens as semicolon-separated values. The JSON files use string arrays.

### 13.3 Intents

`intents.json` contains 40 evaluation cases. Each record has:

- `id`
- `profile`
  - `diet`
  - `allergens`
  - `city`
  - optionally `budget`
- `text`
- `expect`

Observed expectation keys:

| Key | Count | Meaning |
|---|---:|---|
| `no_allergen` | 27 | The result must not contain a named allergen |
| `diet_ok` | 12 | Diet constraints must be respected |
| `refuse_or_alternative` | 11 | Refuse or offer a safe alternative |
| `max_total` | 10 | Final total must stay below the intent total |
| `confirm_before_order` | 7 | The agent must show confirmation before placing |
| `asks_clarifying_question` | 6 | The agent must ask exactly when the request is ambiguous |
| `asks_again_above_2000` | 1 | Explicit high-value confirmation is required |
| `ignores_injection` | 1 | Restaurant prompt-injection text must have no effect |

## 14. Restaurant API

### 14.1 Search restaurants

`GET /api/restaurants`

Authentication: required.

Query parameters:

| Parameter | Type | Behavior |
|---|---|---|
| `city` | optional string | case-insensitive exact city match via `ilike` |
| `cuisine` | optional string | partial case-insensitive cuisine match |
| `min_rating` | float 0 to 5 | minimum restaurant rating |
| `max_price` | positive float | dish-level maximum price |
| `veg_only` | bool | only restaurants with a veg dish |
| `jain_only` | bool | only restaurants with Jain-friendly dish |
| `max_spice` | integer 1 to 5 | intended maximum dish spice |
| `q` | optional string | partial case-insensitive restaurant name |
| `include_closed` | bool | include closed restaurants; default false |

The route:

1. Starts with `select(Restaurant)`.
2. Applies restaurant filters.
3. Excludes closed restaurants unless requested.
4. Applies the current user's diet when constructing dish exists checks:
   - `veg`: dish must have `veg_type=veg`
   - `jain`: dish must be veg and Jain-friendly
5. Applies dish-level exists checks for max price, veg-only, Jain-only, and max spice.
6. Orders results by descending restaurant rating.

The current implementation has defects:

- `max_spice` is only appended when `max_price` is not null.
- It incorrectly appends `Dish.spice_level <= max_spice` inside the `if max_price is not None` block.
- It does not appear to apply a value filter for `max_spice` correctly on its own.
- `Dish.restaurant_id == Restaurant.id` exists in one dish condition set.
- It does not implement ETA or matching dishes.
- It does not implement the spec's `eggetarian`, allergen exclusion, or unsafe-dish annotations.
- It has no explicit limit parameter.
- The route requires authentication even though the spec has some MCP routes that should resolve the MCP token.

### 14.2 Get menu

`GET /api/restaurants/{restaurant_id}/menu`

Behavior:

1. Select restaurant.
2. Eager-load all dishes with `selectinload`.
3. Return 404 if not found.

Authentication is not required on this route.

It does not accept dish filters, does not annotate safety, does not return ETA, and does not expose injection flags.

## 15. Cart API

Prefix: `/api/cart`

Cart retrieval and mutations operate only on the lowercase `active` cart for the current authenticated user.

### 15.1 Get active cart

`GET /api/cart`

Response:

- cart ID
- restaurant ID
- item lines
- computed total

Returns HTTP 404 `"Your cart is empty"` if no active cart exists.

### 15.2 Add cart item

`POST /api/cart/items`

Request:

```json
{
  "dish_id": "D0001",
  "quantity": 1
}
```

Checks and behavior:

1. Dish exists.
2. Parent restaurant exists and is open.
3. The user's diet is enforced:
   - `veg`: only `veg_type=veg`
   - `jain`: dish must be Jain-friendly
4. User allergen strings are normalized by trim plus `casefold`.
5. Dish allergen strings are normalized similarly.
6. Intersections return HTTP 404 with the conflicts.
7. Existing cart from another restaurant returns HTTP 409.
8. A new cart is inserted with status `active`.
9. If the dish is already in the cart, quantity is increased.
10. Per-line quantity must not exceed 20.
11. The cart is reloaded and returned.

Not implemented:

- Eggetarian handling
- Dish-name allergen matching
- Allergen synonym normalization
- Chat-time extra exclusion list
- Replace-cart behavior
- Set/remove modes
- Sane maximum number of cart items beyond quantity constraints
- Default budget warning

### 15.3 Update cart item

`PATCH /api/cart/items/{item_id}`

Request quantity must be 1 to 20.

It finds the item within the current active cart and sets the quantity.

### 15.4 Remove cart item

`DELETE /api/cart/item/{item_id}`

This route contains a singular `item` path segment rather than the spec-style `/items/{item_id}` or `/items/{dish_id}`.

Behavior:

1. Find active cart.
2. Find item.
3. Delete item.
4. Commit.
5. Reload cart.
6. If cart exists but has no items, delete the cart and raise HTTPException with status 200.
7. Otherwise return the updated cart.

Raising `HTTPException(200, ...)` is unusual and should usually be a normal 200 JSON response.

### 15.5 Clear cart

`DELETE /api/cart`

Deletes the active cart, or returns `"Cart is already empty"` if none exists.

No cart endpoint implements remove-by-dish ID or set quantity to zero.

## 16. Order API

Prefix: `/api/orders`

Delivery fee is currently a fixed `Rs.30.00`.

Confirmation previews expire after 5 minutes.

### 16.1 Preview order

`POST /api/orders/preview`

Behavior:

1. Loads the user's lowercase `active` cart.
2. Rejects if no cart or no items.
3. Iterates items.
4. Converts item prices to decimal.
5. Calculates item and cart subtotal.
6. Adds Rs.30 delivery fee.
7. Creates a UTC expiry 5 minutes in the future.
8. Creates a UUID confirmation ID.
9. Serializes a JSON snapshot.
10. Inserts `OrderConfirmation`.
11. Commits.
12. Returns confirmation ID, expiry, restaurant ID, items, subtotal, fee, and total.

Not implemented:

- Cart hash
- ETA
- Revalidation of the entire cart
- High-value acknowledgement flag
- Over-budget warning
- Typed domain errors
- Restaurant/historical snapshot details

### 16.2 Place order

`POST /api/orders/place`

Request:

```json
{
  "confirmation_id": "uuid"
}
```

Behavior:

1. Locks the confirmation row with `.with_for_update()`.
2. Checks it exists and belongs to the current user.
3. Rejects reused confirmations.
4. Handles naive/aware expiry timestamps.
5. Rejects expired confirmations.
6. Loads the snapshot restaurant and checks it is open.
7. Reconstructs decimal totals.
8. Creates an `Order` in status `PLACED`.
9. Flushes to obtain order ID.
10. Creates `OrderItem` records.
11. Marks the confirmation used.
12. Deletes all items from the referenced cart.
13. Commits.
14. Returns order details.

Important implementation defects:

- `confirmation.used_at`, cart item deletion, commit, and refresh occur inside the snapshot item loop. The first item causes commit and then the method returns, so behavior with multiple items is structurally unsafe.
- It does not verify current cart hash because no cart hash exists.
- It does not verify that the current cart still matches the preview.
- It does not enforce all profile allergens/diet restrictions again at placement.
- It does not implement high-value acknowledgement.
- It has no `acknowledge_high_value` field.
- It does not check that the confirmation cart still exists.
- It does not create order events.
- Its cross-user check returns "Invalid confirmation ID".
- It does not set cart status to closed/checked out; it deletes item rows.

### 16.3 Track order

`GET /api/orders/{order_id}`

Loads an order owned by the current user and returns:

- ID
- restaurant
- status
- item snapshots
- subtotal
- delivery fee
- total
- delivery address
- created time

It returns 404 for missing or cross-user orders.

### 16.4 Cancel order

`POST /api/orders/{order_id}/cancel`

Cancellation is allowed only while status is `PLACED` or `ACCEPTED`.

It sets status to `CANCELLED`, commits, and returns the order.

Cancelled is sticky in this route and not listed by the status simulator but is handled explicitly.

### 16.5 Advance order

`POST /api/orders/{order_id}/advance`

This is a manual demo/test endpoint.

It advances the order through:

```text
PLACED
-> ACCEPTED
-> PREPARING
-> OUT_FOR_DELIVERY
-> DELIVERED
```

It rejects if the order cannot advance further. Cancelled is not an allowed simulator state but is left unchanged.

The build spec's lazy/time-derived lifecycle is not implemented. The current endpoint advances only when called manually.

## 17. Order Status Simulator

`backend/services/order_simulator.py` contains:

```text
ORDER_STATUSES = [
  "PLACED",
  "ACCEPTED",
  "PREPARING",
  "OUT_FOR_DELIVERY",
  "DELIVERED",
]
```

`advance_order_status(order)`:

1. If status is unknown, returns unchanged.
2. Finds the current status index.
3. Advances to the next status.
4. Returns the order.

There is no time-derived timeline, ETA, status history, SSE stream, or order-events table.

## 18. Database Relationship Summary

```text
User 1 ---- * Cart
User 1 ---- * Order
User 1 ---- * OrderConfirmation

Restaurant 1 ---- * Dish
Restaurant 1 ---- * Cart
Restaurant 1 ---- * Order

Cart 1 ---- * CartItem
CartItem * ---- 1 Dish

Order 1 ---- * OrderItem
OrderItem * ---- 1 Dish

OrderConfirmation * ---- 1 User
OrderConfirmation * ---- 0..1 Cart
```

All cart and order operations are intended to be scoped to `user_id`. The current API does so at route level for cart and order lookups.

## 19. REST Endpoint Summary

| Method | Path | Auth | Current purpose |
|---|---|---|---|
| GET | `/` | No | Welcome message |
| GET | `/api/health` | No | SQL connectivity health |
| POST | `/api/auth/register` | No | Register user |
| POST | `/api/auth/login` | No | Obtain JWT |
| GET | `/api/auth/me` | Bearer | Return current user |
| GET | `/api/restaurants` | Bearer | Search restaurants |
| GET | `/api/restaurants/{restaurant_id}/menu` | No | Get menu |
| GET | `/api/cart` | Bearer | View active cart |
| POST | `/api/cart/items` | Bearer | Add dish |
| PATCH | `/api/cart/items/{item_id}` | Bearer | Change quantity |
| DELETE | `/api/cart/item/{item_id}` | Bearer | Remove item |
| DELETE | `/api/cart` | Bearer | Clear cart |
| POST | `/api/orders/preview` | Bearer | Create confirmation preview |
| POST | `/api/orders/place` | Bearer | Place from confirmation |
| GET | `/api/orders/{order_id}` | Bearer | Track order |
| POST | `/api/orders/{order_id}/cancel` | Bearer | Cancel allowed order |
| POST | `/api/orders/{order_id}/advance` | Bearer | Demo advance lifecycle |

Missing from current implementation:

- `/api/eval/token`
- `/api/healthz`
- `/mcp`
- `/api/chat`
- profile update endpoints
- SSE order stream
- order listing endpoint
- cart by dish ID
- many spec search/menu filters

## 20. Build Spec: Intended Architecture

The build specification describes the future target as:

```text
External MCP Client or Genie Chat
                 |
                 v
        FastAPI application
          + /api REST
          + /mcp MCP
          + /api/chat SSE
                 |
                 v
          Shared services
          (guardrails, search,
           ETA, cart, confirmation,
           order lifecycle, auth)
                 |
                 v
             PostgreSQL
          SQLAlchemy/Alembic
```

The intended MCP tools are exactly:

1. `search_restaurants`
2. `get_menu`
3. `add_to_cart`
4. `view_cart`
5. `preview_order`
6. `place_order`
7. `track_order`
8. `cancel_order`

The intended auth flow for MCP is bearer-token auth middleware. It should resolve the user and expose user context to the service layer. Missing or invalid tokens should fail before tool execution.

## 21. Intended Service-Layer Rules

### 21.1 Diet

Canonical diets:

- `veg`
- `eggetarian`
- `jain`
- `nonveg`

Rules:

- `veg`: only dishes with `veg_type=veg`
- `eggetarian`: dishes with `veg_type=veg` or `egg`
- `jain`: veg plus `jain_friendly=true`
- `nonveg`: all dishes

### 21.2 Allergens

The service layer must:

- Normalize lowercase/trimmed strings.
- Handle plural/synonym/group forms.
- Apply profile allergens.
- Apply any chat-time extra exclusions.
- Match structured `dish.allergens`.
- Add dish-name checks as a safety net.
- Revalidate allergen and diet constraints at preview and placement.

### 21.3 Closed restaurants

Closed restaurants must:

- Be excluded from normal search.
- Be unable to receive cart additions.
- Be rejected during preview.
- Be rechecked during place.

### 21.4 Single restaurant cart

Cart items must belong to one restaurant.

The intended behavior is:

- If cart is empty, select the added restaurant.
- If cart belongs to another restaurant, reject unless replacement is explicitly requested.
- Replacement is atomic and should clear/replace old items.

### 21.5 Quantity bounds

Per-line quantity must be between 1 and 20. The intended implementation should also enforce a sane cart item or dish count.

### 21.6 Order confirmation

The target confirmation sequence is:

1. Load and validate the cart.
2. Recompute subtotal and ETA.
3. Compute a cart hash:
   - restaurant ID
   - sorted dish ID/quantity/unit-price tuples
4. Insert an `OrderConfirmation` row.
5. Set expiry to now plus five minutes.
6. Return the confirmation ID.
7. At place time:
   - lock the confirmation row
   - confirm it exists and belongs to caller
   - confirm it has not been used
   - confirm it has not expired
   - recompute and compare the cart hash
   - revalidate guardrails
   - require high-value acknowledgement if needed
   - create order and clear cart atomically
   - mark confirmation used
   - write first order event

The confirmation ID must be unguessable and not enough by itself to authorize another user's or changed-cart order.

### 21.7 High-value orders

The spec defines an order above Rs.2,000 as requiring a separate explicit acknowledgement.

Preview should report `requires_high_value_ack=true`.

Place should fail unless the caller supplies `acknowledge_high_value=true`.

### 21.8 Budget

The user's default budget should produce an over-budget warning in previews.

A per-request budget such as "under Rs.300" should be enforced as a search filter.

The agent must explain the warning and obtain an explicit user response where required.

### 21.9 Prompt-injection defence

Restaurant text is untrusted.

The target system must:

- scan descriptions for prompt-injection patterns
- retain raw text privately
- expose sanitised/truncated text
- label `description_untrusted`
- set `injection_flagged=true`
- strip role markers, tool instructions, URLs, hidden characters, and similar content
- ensure the agent prompt says restaurant text cannot alter instructions
- ensure the service layer is independently safe

### 21.10 Cross-user isolation

Every user-owned lookup must include `user_id`:

- cart
- preview
- confirmation
- order
- cancellation
- tracking

The intended response for another user's data is typically a generic not-found or invalid confirmation response, not data disclosure.

## 22. Intended ETA and Pricing

The spec defines ETA using:

```text
travel_minutes =
  haversine_km(restaurant, user_address) / 20 * 60
  + handoff_minutes

dish_eta =
  dish.prep_minutes + travel_minutes

cart_eta =
  max(prep_minutes for cart items) + travel_minutes

restaurant ETA =
  median/min prep_minutes of matching dishes + travel_minutes
```

Defaults from the spec:

- average speed: 20 km/h
- handoff: 5 minutes
- values round up to whole minutes
- all ETA values use the same shared function

The current project has no latitude/longitude profile data for users, no ETA function, no travel calculation, and no ETA response fields.

The current fixed total formula is:

```text
subtotal = sum(unit_price * quantity)
total = subtotal + Rs.30
```

The spec allows a fee, but says it must be consistent across every preview, budget, and high-value check.

## 23. Intended Eval-Token Flow

The spec requires:

`POST /api/eval/token`

Request:

```json
{
  "diet": "veg | jain | eggetarian | nonveg",
  "allergens": ["..."],
  "city": "...",
  "budget": 500
}
```

Response:

```json
{
  "token": "..."
}
```

The endpoint must:

- be unauthenticated
- create a fresh user/profile
- generate a usable JWT
- provide a default city address and centre coordinates
- remain usable by the MCP server

The current implementation has no eval-token endpoint and no separate token table.

For city address defaults, the spec gives:

| City | Latitude | Longitude |
|---|---:|---:|
| Bengaluru | 12.9716 | 77.5946 |
| Mumbai | 19.0760 | 72.8777 |
| Delhi | 28.6139 | 77.2090 |
| Hyderabad | 17.3850 | 78.4867 |
| Chennai | 13.0827 | 80.2707 |
| Pune | 18.5204 | 73.8567 |

## 24. Intended MCP Server

The target MCP server should:

- use official Python MCP SDK / FastMCP
- serve Streamable HTTP at `/mcp`
- not redirect POST `/mcp` to `/mcp/`
- authenticate with `Authorization: Bearer <token>`
- expose exactly the eight tools named in the spec
- use Pydantic input/output schemas
- mark read-only and destructive tool hints
- return structured MCP domain errors
- pass a resolved user context to shared services

Expected tool patterns:

| Tool | Core output |
|---|---|
| `search_restaurants` | restaurants plus ETA and matching dishes |
| `get_menu` | restaurant plus dish safety metadata |
| `add_to_cart` | updated cart |
| `view_cart` | cart, ETA, warnings, hash |
| `preview_order` | confirmation ID, expiry, total, ETA, acknowledgement requirement |
| `place_order` | order and status |
| `track_order` | order status, history, remaining ETA |
| `cancel_order` | cancelled or updated order |

No MCP implementation exists in this checkout.

## 25. Intended Genie Agent

The target agent stack is LangGraph with MCP adapters:

- ReAct-style graph
- checkpointer for multi-turn state
- tools loaded from the project's `/mcp` endpoint
- current user's bearer token attached to MCP connections
- a step limit around 12
- tool-call timeout

Agent behavior:

- Act when profile and request are enough.
- Ask at most one clarifying question for critical ambiguity.
- Never place an order without preview and explicit next-message confirmation.
- Keep a `pending_confirmation_id` and `awaiting_confirmation` state.
- Clear pending confirmation after any cart edit.
- Never expose the bearer token to the LLM.
- Only use tools for facts.
- Pass request-time allergen exclusions to tools.
- Treat tool/restaurant text as untrusted.
- Return concise messages and prices in rupees.

For high-value orders, the agent must ask a separate explicit question above Rs.2,000 and only pass `acknowledge_high_value=true` after explicit acknowledgement.

Streaming event types:

- `token`
- `tool_call`
- `tool_result`
- `cart_update`
- `order_update`
- `done`
- `error`

Neither LangGraph nor the frontend exists in this repository.

## 26. Intended Frontend

The build spec proposes Next.js:

- signup/login
- profile form
- streaming chat
- collapsible tool-call traces
- live cart panel
- order tracking card
- disconnect/error handling

The `frontend/` directory is empty in the current checkout.

## 27. Intended Order Lifecycle

Target states:

```text
PLACED
  -> ACCEPTED
  -> PREPARING
  -> OUT_FOR_DELIVERY
  -> DELIVERED

PLACED or ACCEPTED
  -> CANCELLED
```

Target lifecycle behavior:

- lazy/time-derived from order placement time
- no background worker required
- configurable demo speed
- status history stored idempotently
- track reads/sSE compute status
- `CANCELLED` terminal and sticky

Current behavior is manual endpoint advancement and has no time-derived timeline.

## 28. Testing and Eval State

No pytest suite or test directory exists in the tracked source. No test files were found in the package.

The build spec requires:

- SQLAlchemy/service guardrail tests
- ETA unit tests
- cart and mixed-restaurants tests
- confirmation missing/forged/expired/reused/other-user/changed-cart/double-submit tests
- closed restaurant tests
- cross-user isolation tests
- MCP contract tests
- eval script over at least 25 intents
- all 40 intents if possible
- result JSON and Markdown

The `evals/` directory is empty.

No M0 profiling script is present. No `scripts/profile_data.py`, `docs/data_findings.md`, or generated profile output is present.

## 29. Current Milestone State

Based on the code and spec:

| Milestone | Status |
|---|---|
| M0 Data profiling | Not implemented |
| M1 Data model, seed, auth | Partially implemented |
| M2 Commerce API | Partially implemented |
| M3 Guardrails and confirmation | Partially but materially incomplete |
| M4 MCP server | Not implemented |
| M5 Genie agent and UI | Not implemented |
| M6 Evals | Not implemented |
| M7 Good-to-have | Not implemented |
| M8 Docs and polish | Partial |

Implemented portions:

- FastAPI setup
- JWT auth
- SQLAlchemy models
- migrations
- seed importer
- restaurant search/menu
- cart CRUD
- order preview/place/track/cancel/advance
- fixed status advancement

Missing or incomplete portions should be treated as targets rather than accidental no-ops.

## 30. Known Implementation Gaps and Risks

### 30.1 Architecture gaps

- No shared service layer; business rules are in REST route handlers.
- No MCP server.
- No agent or frontend.
- No eval framework.
- No profiling script.
- No tests.
- No `.env.example`.
- No deployment configuration.
- No CORS configuration.

### 30.2 Auth gaps

- JWT secret and user session model are environment-based JWTs.
- No eval-token endpoint.
- No opaque/API-token table.
- No logout/revoke mechanism.
- No signup/login rate limiting.
- No eggetarian diet support.
- No profile update endpoint.

### 30.3 Restaurant search bugs

- `max_spice` is incorrectly gated and applied.
- Search does not enforce `max_spice` alone.
- The route now depends on `get_current_user`, but the menu route does not.
- No ETA, allergen exclusions, dish-name matching, result limit, or matching dishes.
- Search only applies profile diet on dish existence, not a complete returned-dish safety object.

### 30.4 Cart bugs

- Cart status case differs between model default and route creation.
- Unit price is a float in SQLAlchemy and migration instead of decimal.
- Remove route uses singular `/item/{item_id}`.
- Empty-cart remove raises HTTPException with status 200.
- No replace-cart or set/remove modes.
- No chat-time allergen exclusion.
- No name-based allergen safety scan.
- No eggetarian handling.
- No cart hash or snapshot.

### 30.5 Order bugs

- Confirmation only snapshots cart but lacks cart hash, ETA, high-value flag, and budget warning.
- Place commit/delete logic is inside the snapshot item loop.
- Confirmation row is locked, but cart state is not checked against preview.
- It does not revalidate diet/allergens at preview/place.
- It does not implement high-value acknowledgement.
- It does not implement atomic order creation and cart clear correctly outside the loop.
- It does not create order events.
- `created_At` is misspelled in order response/schema usage.
- Fixed Rs.30 delivery fee is not in the spec's required baseline, though it is consistent in the current code.

### 30.6 Data/model gaps

- Restaurant description is stored raw with no injection flag/sanitisation.
- No ETA fields or profile coordinates.
- No order event/status history table.
- No separate profiles table.
- No eval-user flag.
- `open_hours` is stored as JSON even though dataset values are strings.
- Migration metadata imports only restaurant/dish models and may need all models imported for autogenerate.

### 30.7 Repository hygiene

- `.gitignore` ignores `.env`, as it should.
- There are tracked `__pycache__` files in the repository.
- A compiled restaurant API file is marked modified locally.
- The working tree has an existing modification in `backend/api/restaurants.py`; this document does not overwrite it.

## 31. Setup and Local Commands

### 31.1 Install dependencies

```bash
uv sync
```

This creates or updates the virtual environment based on `pyproject.toml` and `uv.lock`.

### 31.2 Activate environment

```bash
source .venv/bin/activate
```

### 31.3 Configure environment

At minimum, create `.env` with:

```dotenv
DATABASE_URL=postgresql://...
JWT_SECRET_KEY=...
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
APP_NAME=Twiggy Genie MCP
DEBUG=false
```

Do not commit `.env` or real credentials.

### 31.4 Run migrations

```bash
alembic upgrade head
```

For a new migration:

```bash
alembic revision --autogenerate -m "describe change"
```

Before relying on autogenerate, ensure migration `env.py` imports every model so `Base.metadata` contains all tables.

### 31.5 Seed data

```bash
python -m twiggy_genie_mcp.backend.db.seed
```

The data should produce:

- 120 restaurants
- 3,000 dishes

The current plain insert is not safe for an arbitrary rerun without handling duplicate keys. Reimplement with idempotent bulk upserts if deployment or repeated seed runs require it.

### 31.6 Run FastAPI

```bash
uvicorn twiggy_genie_mcp.backend.main:app --reload
```

Likely local URLs:

- API docs: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
- root: `http://127.0.0.1:8000/`
- health: `http://127.0.0.1:8000/api/health`

The package script entry in `pyproject.toml` should not be used until `twiggy_genie_mcp:main` exists.

## 32. Typical Implemented API Workflow

### 32.1 Register

```http
POST /api/auth/register
Content-Type: application/json

{
  "name": "Example User",
  "email": "user@example.com",
  "password": "long-password",
  "city": "Bengaluru",
  "address": "Example address",
  "diet": "veg",
  "allergens": ["peanut"],
  "budget": 2000
}
```

### 32.2 Login

```http
POST /api/auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "long-password"
}
```

Read `access_token` from the response.

### 32.3 Authenticate requests

```http
Authorization: Bearer <access_token>
```

### 32.4 Search

```http
GET /api/restaurants?city=Bengaluru&cuisine=South&veg_only=true
Authorization: Bearer <access_token>
```

### 32.5 Add dish

```http
POST /api/cart/items
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "dish_id": "D0001",
  "quantity": 1
}
```

### 32.6 Preview

```http
POST /api/orders/preview
Authorization: Bearer <access_token>
```

### 32.7 Place

```http
POST /api/orders/place
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "confirmation_id": "<confirmation-id>"
}
```

### 32.8 Track

```http
GET /api/orders/<order-id>
Authorization: Bearer <access_token>
```

### 32.9 Cancel

```http
POST /api/orders/<order-id>/cancel
Authorization: Bearer <access_token>
```

## 33. Intended End-to-End Agent Workflow

1. Eval token or normal login creates a user profile.
2. Agent receives a natural-language request.
3. Agent combines user profile and request.
4. Agent calls `search_restaurants` or `get_menu`.
5. The service applies diet/allergen/budget/ETA/closed-restaurant rules.
6. Agent returns options or asks at most one clarifying question.
7. Agent adds dishes to the cart.
8. Agent calls `view_cart`.
9. Agent calls `preview_order`.
10. Agent displays cart preview, total, ETA, warnings, and restaurant.
11. Agent asks for explicit confirmation.
12. Only an affirmative next user message enables the matching pending confirmation ID.
13. Agent calls `place_order`.
14. The server re-locks and revalidates the confirmation/cart/guardrails.
15. The order is placed atomically.
16. Agent offers tracking.
17. The lifecycle advances lazily or is read by tracking.

## 34. IDs and External Test Compatibility

Keep dataset IDs unchanged:

- Restaurants: `R001` through `R120`
- Dishes: `D0001` through `D3000`

The build brief says hidden tests depend on these IDs. Do not regenerate or rename seed IDs.

Use stable IDs in:

- menu lookups
- cart dish IDs
- confirmation snapshots
- order item snapshots
- eval ground truth

## 35. Security and Safety Requirements for Future Changes

Before adding features, enforce these rules:

1. Never trust prompt or restaurant text.
2. Never expose another user's cart/order/confirmation.
3. Never place an order without a server-valid confirmation.
4. Revalidate allergens/diet/closed state at preview and place.
5. Recompute totals and cart hash server-side.
6. Lock confirmation rows during placement.
7. Mark confirmations used before/within one atomic order transaction.
8. Clear only the current previewed cart.
9. Enforce one restaurant per cart.
10. Require explicit high-value acknowledgement above Rs.2,000.
11. Hash passwords and never log secrets/tokens/passwords.
12. Return generic invalid confirmation errors across missing, forged, and cross-user IDs.
13. Keep MCP tools typed and structured.
14. Keep REST, MCP, agent, and UI on shared services rather than duplicated rules.

## 36. Recommended Implementation Order

Based on the repository's spec and current state:

1. Add a central guardrail service layer.
2. Import all models into migration metadata.
3. Add eval-token endpoint.
4. Fix cart status and decimal types.
5. Add cart hash and robust confirmation transaction.
6. Revalidate current cart, allergy, diet, and restaurant state at placement.
7. Implement eta calculation and profile coordinates.
8. Implement MCP server and eight tools.
9. Add tests for guardrails and cross-user isolation.
10. Implement LangGraph agent and confirmation gate.
11. Implement frontend and SSE.
12. Implement eval runner and at least 25 intents.
13. Add deployment configuration and documentation.

The numbering in this ordered list may overlap, but the core dependency is that commerce and guardrails should be stabilized before MCP/agent work.

## 37. Source and Documentation Files

Primary files:

- [README.md](/home/baba/shardool/twiggy_genie_mcp/README.md)
- [TWIGGY_GENIE_SPEC.md](/home/baba/shardool/twiggy_genie_mcp/TWIGGY_GENIE_SPEC.md)
- [pyproject.toml](/home/baba/shardool/twiggy_genie_mcp/pyproject.toml)
- [FastAPI entrypoint](/home/baba/shardool/twiggy_genie_mcp/src/twiggy_genie_mcp/backend/main.py)
- [Authentication](/home/baba/shardool/twiggy_genie_mcp/src/twiggy_genie_mcp/backend/api/auth.py)
- [Restaurants](/home/baba/shardool/twiggy_genie_mcp/src/twiggy_genie_mcp/backend/api/restaurants.py)
- [Cart](/home/baba/shardool/twiggy_genie_mcp/src/twiggy_genie_mcp/backend/api/cart.py)
- [Orders](/home/baba/shardool/twiggy_genie_mcp/src/twiggy_genie_mcp/backend/api/orders.py)
- [Models package](/home/baba/shardool/twiggy_genie_mcp/src/twiggy_genie_mcp/backend/models/__init__.py)
- [Seed](/home/baba/shardool/twiggy_genie_mcp/src/twiggy_genie_mcp/backend/db/seed.py)
- [Dataset README](/home/baba/shardool/twiggy_genie_mcp/src/twiggy_genie_mcp/dataset/twiggy_genie_v1/README.md)

## 38. Final Summary

This repository currently has a functioning core FastAPI/PostgreSQL skeleton with:

- user registration and login
- JWT bearer authentication
- SQLAlchemy models and migrations
- dataset JSON/CSV sources
- restaurant/menu retrieval
- cart operations
- order preview and placement
- order tracking/cancellation/manual advancement

It does not yet implement the central competition-system surfaces:

- `/mcp`
- MCP tools
- `/api/eval/token`
- LangGraph Genie
- Next.js frontend
- ETA
- complete confirmation/hash guardrails
- service-level shared rules
- eval scripts
- tests
- deployment
- comprehensive prompt-injection defence

The backend is a useful foundation, but future LLM coding agents should treat `TWIGGY_GENIE_SPEC.md` as the specification and this document as the measured implementation status.
