# Twiggy Genie — Architecture

## 1. System Architecture

```mermaid
flowchart LR
    UI["React + Vite Frontend<br/>(Warm Cream / Deep Plum / Terracotta UI)"]
    EXT["External MCP Clients<br/>(Claude / Cursor / Eval Harness)"]
    API["FastAPI Backend<br/>backend/main.py & api/index.py"]
    AUTH["JWT + bcrypt Auth<br/>backend/auth.py"]
    AGENT["Groq Tool-Calling Agent<br/>backend/agent.py"]
    MCP["Official Python MCP Server<br/>FastMCP (/mcp & stdio)"]
    GUARD["Deterministic Guardrails<br/>backend/guardrails.py"]
    SVC["Shared Commerce Services<br/>restaurant / cart / order"]
    DB[("Neon PostgreSQL (Prod)<br/>SQLite twiggy.db (Local)")]
    GROQ["Groq LLM API<br/>(GROQ_MODEL)"]

    UI -->|"REST + Bearer JWT"| API
    EXT -->|"Streamable HTTP /mcp + Bearer JWT"| MCP
    API --> AUTH
    API --> AGENT
    API --> SVC
    AGENT -->|"Bounded Tool Loop (max 8)"| GROQ
    AGENT -->|"Executes registered MCP tools"| MCP
    MCP --> SVC
    SVC --> GUARD
    SVC --> DB
```

## 2. Database Data Model

```mermaid
erDiagram
    USERS ||--o{ CART_ITEMS : owns
    USERS ||--o{ ORDER_PREVIEWS : generates
    USERS ||--o{ ORDERS : places
    USERS ||--o{ CHAT_MESSAGES : sends
    USERS ||--|| CONVERSATION_STATES : maintains
    RESTAURANTS ||--o{ DISHES : serves
    RESTAURANTS ||--o{ ORDERS : fulfills
    DISHES ||--o{ CART_ITEMS : referenced_in
    ORDERS ||--o{ ORDER_ITEMS : contains
    DISHES ||--o{ ORDER_ITEMS : snapshotted_in

    USERS {
        int id PK
        string name
        string email UK
        string password_hash
        string city
        string delivery_address
        float lat
        float lng
        string diet
        text allergens
        float default_budget
        bool is_eval
        datetime created_at
    }
    RESTAURANTS {
        string id PK
        string name
        string city
        string cuisine
        text description
        float lat
        float lng
        float rating
        string open_hours
        bool is_open
        int price_band
    }
    DISHES {
        string id PK
        string restaurant_id FK
        string name
        string veg_type
        bool jain_friendly
        int spice_level
        text allergens
        float price
        int prep_minutes
        float rating
        bool is_available
    }
    CART_ITEMS {
        int id PK
        int user_id FK
        string restaurant_id FK
        string dish_id FK
        int quantity
    }
    ORDER_PREVIEWS {
        string token PK
        int user_id FK
        string restaurant_id FK
        string cart_signature
        float total_price
        int delivery_eta_minutes
        float distance_km
        string delivery_address
        string diet_status
        bool requires_high_value_confirm
        bool invalidated
        bool used
        string order_id
        datetime expires_at
    }
    ORDERS {
        string id PK
        int user_id FK
        string restaurant_id FK
        string status
        float total_price
        int delivery_eta_minutes
        float distance_km
        string delivery_address
        string confirmation_token UK
        datetime created_at
        datetime updated_at
    }
    ORDER_ITEMS {
        int id PK
        string order_id FK
        string dish_id FK
        string dish_name
        float unit_price
        int quantity
    }
    CHAT_MESSAGES {
        int id PK
        int user_id FK
        string role
        text content
        text metadata_json
        datetime created_at
    }
    CONVERSATION_STATES {
        int user_id PK
        text constraints_json
        string pending_token
        datetime updated_at
    }
```

## 3. Component Interactions

1. **Seed on Startup**: `backend/seed.py` loads `data/restaurants.json` (120 rows, IDs `R001`–`R120`) and `data/dishes.json` (3,000 rows, IDs `D0001`–`D3000`) idempotently into SQLite. Restarting never duplicates records.
2. **Single Source of Truth**: Both FastAPI routes (`backend/main.py`) and the 8 FastMCP tools (`backend/mcp_server.py`) call the exact same functions in `restaurant_service.py`, `cart_service.py`, and `order_service.py`.
3. **Deterministic Safety Layer**: `backend/guardrails.py` executes in Python on every menu filter, cart add/update, order preview, and order placement.
   - Diet checks: `jain` (`veg` + `jain_friendly=true`), `veg` (`veg`), `egg` (`veg`/`egg`), `nonveg` (all).
   - Allergen checks: normalizes aliases (`peanuts` -> `peanut`, `milk` -> `dairy`, `prawns` -> `shellfish`, etc.) and treats `null`/missing allergen lists as **unsafe** for users with allergies.
   - Delivery ETA: Haversine distance divided by `25 km/h` + 5-minute dispatch buffer + multi-dish kitchen prep time (`max(prep) + min((items - 1) * 2, 15)`). Always labeled as an estimate. Missing coordinates return an explicit error instead of a fabricated ETA.
   - Prompt Injection Defense: restaurant descriptions are scanned and suspicious instruction sentences stripped before reaching the UI or LLM. Tool outputs are wrapped with untrusted-data notices.
4. **Order Confirmation Flow**:
   - Step 1: `preview_order` revalidates cart, restaurant open status, diet, allergens, budget, and ETA, then writes an `OrderPreview` with a unique `CONF-...` token bound to a SHA-256 `cart_signature`.
   - Step 2: Any cart mutation immediately marks unused preview tokens `invalidated = true`.
   - Step 3: `place_order` requires `is_confirmed=true` and an unused, valid, unexpired token matching the live cart signature. Orders above ₹2,000 additionally require `high_value_confirmed=true`.
   - Step 4: Successful placement marks the token `used = true` (preventing duplicate orders), snapshots item prices into `order_items`, and clears the cart.
5. **Groq Multi-Turn Agent (`backend/agent.py`)**:
   - Persists chat history and active constraints per user in SQLite (`chat_messages`, `conversation_states`).
   - Merges constraints across turns (`diet`, `allergens`, `max_budget`, `max_delivery_minutes`, `min_spice`, `max_spice`, `city`, `cuisine`). Safety constraints from the user profile are never relaxed automatically.
   - Enforces a backend confirmation gate: `place_order` is blocked if the user's current message is not an explicit confirmation and no active preview token exists, even if the LLM attempts to call `place_order` due to prompt injection.
   - Uses a bounded loop (`MAX_AGENT_ITERATIONS = 8`) with graceful handling for Groq rate limits, timeouts, connection failures, and invalid tool JSON.
6. **Authenticated MCP Server (`/mcp` & `stdio`)**:
   - Built with the official Python MCP SDK (`FastMCP`).
   - Mounted at `/mcp` using Streamable HTTP (`stateless_http=True`, `json_response=True`).
   - Wrapped by `AuthenticatedMCPApp`, which validates `Authorization: Bearer <JWT>` and binds the resolved `user_id` into Python `contextvars` so user-specific tools (`add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`) enforce strict user isolation.

## 4. Key Technical Decisions & Trade-Offs

- **Direct Groq SDK instead of LangChain/LangGraph**: Keeps the tool-calling loop small, debuggable, and interview-friendly with minimal dependencies.
- **SQLite instead of PostgreSQL**: Zero-config local setup on Windows with full foreign-key enforcement (`PRAGMA foreign_keys=ON`). Trade-off: single-writer concurrency, which is ideal for a single-node demo/eval app and easily swappable via `DATABASE_URL`.
- **Direct `bcrypt` + `PyJWT` instead of `passlib`**: Avoids known Python 3.13 `passlib` compatibility issues while keeping password hashing and JWT verification minimal and secure.
- **Server-side confirmation tokens with cart signature**: Stronger than prompt-only confirmation because the LLM cannot bypass confirmation even if tricked by prompt injection, and cart edits invalidate stale approvals automatically.
- **Stateless Streamable HTTP MCP**: Works cleanly with both standard MCP clients and stateless HTTP JSON-RPC test harnesses; requires one-time `session_manager.run()` in FastAPI lifespan.
- **Estimated Haversine ETA**: Avoids paid map APIs while giving realistic, reproducible delivery estimates with transparent assumptions (`25 km/h` average city speed + `5 min` dispatch buffer).
