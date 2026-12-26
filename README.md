# Twiggy Genie AI

AI-powered food ordering platform built for the **India AI Open — AI Engineer Round 2** competition.

Users can browse restaurants or order food in plain English (for example: *"Order something spicy under ₹300, delivered within 30 minutes, without peanuts. I am vegetarian."*). The platform enforces strict deterministic dietary, allergen, budget, ETA, high-value, and prompt-injection guardrails in Python, exposes all eight commerce tools through an authenticated **Model Context Protocol (MCP)** server, and connects to a **Groq** multi-turn tool-calling agent.

---

## Problem Statement

LLM-only food assistants often hallucinate menu items, ignore allergies, exceed budgets, get fooled by prompt injections hidden inside restaurant descriptions, or place orders without explicit user confirmation. **Twiggy Genie** separates conversational planning (Groq LLM) from enforcement (deterministic FastAPI + SQLite + MCP guardrails) so safety and correctness never depend solely on prompts.

---

## Features & Completion Status

| Feature | Status | Details |
| --- | --- | --- |
| Landing Page & Onboarding | Completed & Tested | Hero dining showcase, feature highlights, Sign In / Get Started flows (`LandingPage.jsx`) |
| Authentication & User Profiles (JWT + bcrypt) | Completed & Tested | Register, login, profile read/update, default budget (₹), standard + custom allergen input, `POST /api/eval/token` |
| Dataset Seeding (`R001`–`R120`, `D0001`–`D3000`) | Completed & Tested | Auto-seeds SQLite idempotently from `data/*.json` preserving original IDs |
| Restaurant Search & Filtered Menus | Completed & Tested | Filter by query, city, cuisine, rating, price band, open status, diet, allergens, spice, ETA |
| Food Item Images & Dashboard | Completed & Tested | 47 curated dish photos in `frontend/public/images/dishes/` with fallback SVG and animated `GenieRobot` assistant |
| Cart Management | Completed & Tested | Add, update qty, remove, clear, server-side totals, single-restaurant enforcement |
| Order Preview, Confirmation & Lifecycle | Completed & Tested | `CONF-...` confirmation token bound to cart SHA-256 signature, duplicate prevention, > ₹2,000 double confirm, simulated lifecycle tracking & cancellation |
| Deterministic Guardrails & ETA | Completed & Tested | Veg/egg/non-veg/Jain checks, alias-aware allergen blocking, conservative unknown-allergen rejection, default budget enforcement, Haversine ETA (`25 km/h` + `5 min` buffer) |
| Prompt Injection Protection | Completed & Tested | Strips/flags suspicious instructions in restaurant descriptions, wraps tool outputs as untrusted data, blocks autonomous `place_order` |
| Official Python MCP Server (8 tools) | Completed & Tested | `FastMCP` supporting authenticated Streamable HTTP (`/mcp`) and `stdio` |
| Groq Multi-Turn AI Agent (Text & Voice) | Completed & Tested | Bounded tool-calling loop (`max 8`), persistent multi-turn constraints (budget, diet, allergens, ETA), voice transcription (`/api/voice/transcribe`), confirmation gate |
| React + Vite Frontend | Completed & Built | Warm cream, deep plum & terracotta food-ordering UI connected to FastAPI |
| Evaluation Suite (`data/intents.json`, 40 cases) | Deterministic Passed (40/40) | Automated `pytest` (25/25) + deterministic evaluation harness |

---

## Tech Stack

- **Frontend:** React 18, Vite 5, Custom CSS (warm cream `#F8F4EE`, deep plum `#58355E`, terracotta `#E58B76`)
- **Backend:** Python 3.12 / 3.13, FastAPI, SQLAlchemy, PostgreSQL (`psycopg[binary]`) / SQLite
- **Database & Hosting:** **Vercel** (Vite static CDN + Python serverless function `api/index.py`) & **Neon Serverless PostgreSQL** (local dev uses SQLite `twiggy.db`)
- **Live Deployment:** [https://twiggy-genie-swart-ten.vercel.app](https://twiggy-genie-swart-ten.vercel.app)
- **AI Agent:** Groq Python SDK (`GROQ_API_KEY`, configurable `GROQ_MODEL`, default `qwen/qwen3.8-27b`) + browser MediaRecorder voice ordering
- **MCP Server:** Official Python MCP SDK (`FastMCP`, Streamable HTTP `/mcp` + `stdio`)
- **Auth:** `bcrypt` password hashing + `PyJWT` Bearer tokens
- **Testing:** `pytest`, FastAPI `TestClient`, `httpx`

---

## Architecture

Twiggy Genie separates conversational planning (Groq LLM) from deterministic safety enforcement (FastAPI + Neon PostgreSQL + MCP):

```text
React + Vite UI (Landing, Auth, Dashboard + GenieRobot, Menu, Genie Chat, Cart, Orders, Profile)
        │  REST /api/* + Voice /api/voice/transcribe (Vercel rewrites -> api/index.py)
        ▼
FastAPI Backend (backend/main.py via api/index.py)
  ├── Auth & Profiles (JWT + bcrypt, diet, default_budget, standard + custom allergens)
  ├── Groq Multi-Turn Agent (backend/agent.py) ──► Bounded tool loop + constraint memory
  ├── Deterministic Guardrails (backend/guardrails.py) ──► Diet, allergen, budget, ETA, injection filter
  ├── Commerce Services (restaurant_service, cart_service, order_service) ──► Neon PostgreSQL (Prod) / SQLite (Local)
  └── Official MCP Server (backend/mcp_server.py) ──► /mcp/ (Streamable HTTP) & stdio
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for the full system design and data flow.

---

## Folder Structure

```text
Twiggy_Genie/
├── backend/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   ├── auth.py
│   ├── seed.py
│   ├── guardrails.py
│   ├── restaurant_service.py
│   ├── cart_service.py
│   ├── order_service.py
│   ├── mcp_server.py
│   └── agent.py
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Navbar.jsx
│   │   │   └── OrderConfirmModal.jsx
│   │   ├── pages/
│   │   │   ├── AuthPage.jsx
│   │   │   ├── HomePage.jsx
│   │   │   ├── MenuPage.jsx
│   │   │   ├── GenieChatPage.jsx
│   │   │   ├── CartPage.jsx
│   │   │   ├── OrdersPage.jsx
│   │   │   └── ProfilePage.jsx
│   │   ├── services/
│   │   │   └── api.js
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── style.css
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── data/
│   ├── restaurants.json
│   ├── dishes.json
│   ├── intents.json
│   ├── restaurants.csv
│   ├── dishes.csv
│   └── README.md
├── tests/
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_restaurants.py
│   ├── test_cart.py
│   ├── test_orders.py
│   ├── test_guardrails.py
│   └── test_mcp.py
├── evaluation/
│   ├── evaluate.py
│   └── results.json
├── .env.example
├── .gitignore
├── requirements.txt
├── ARCHITECTURE.md
└── README.md
```

---

## Setup Instructions (Windows + VS Code)

### 1. Install Python dependencies

```powershell
python -m pip install -r requirements.txt
```

### 2. Configure environment variables

Copy `.env.example` to `.env`:

```powershell
Copy-Item .env.example .env
```

Generate a strong `JWT_SECRET`:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Open `.env` and set:

```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=qwen/qwen3.8-27b
JWT_SECRET=paste_generated_secret_here
DATABASE_URL=sqlite:///./twiggy.db
ACCESS_TOKEN_EXPIRE_MINUTES=60
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
MCP_USER_TOKEN=
EVAL_API_KEY=
```

How to get a free **Groq API Key**:
1. Go to [https://console.groq.com](https://console.groq.com) and sign in.
2. Create an API key under **API Keys**.
3. Paste it into `GROQ_API_KEY` inside `.env`. Never commit `.env` to Git.

### 3. Start the Backend (FastAPI + SQLite + `/mcp`)

SQLite (`twiggy.db`) is automatically created and seeded from `data/restaurants.json` and `data/dishes.json` on startup.

```powershell
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

- API Health: `http://127.0.0.1:8000/api/health`
- Swagger Docs: `http://127.0.0.1:8000/docs`
- Authenticated MCP Endpoint: `http://127.0.0.1:8000/mcp/`

### 4. Start the Frontend (React + Vite)

Open a second terminal in VS Code:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

---

## Demo Login Credentials

These accounts are automatically seeded for testing/demo purposes only:

| Role | Email | Password | City | Diet | Allergens |
| --- | --- | --- | --- | --- | --- |
| Demo Veg User | `demo@twiggy.ai` | `DemoUser123!` | Bengaluru | `veg` | `peanut` |
| Jain Foodie | `jain@twiggy.ai` | `JainUser123!` | Mumbai | `jain` | `gluten` |
| Allergy Safe User | `allergy@twiggy.ai` | `SafeUser123!` | Chennai | `nonveg` | `shellfish` |

---

## MCP Server Usage

All **eight** commerce tools are exposed by `backend/mcp_server.py` using the official Python MCP SDK (`FastMCP`):

1. `search_restaurants`
2. `get_menu`
3. `add_to_cart`
4. `view_cart`
5. `preview_order`
6. `place_order`
7. `track_order`
8. `cancel_order`

### Option A: Streamable HTTP (`/mcp`) — Recommended for External Clients & Evaluators

1. Get a Bearer JWT token from `POST /api/eval/token` (or `/api/auth/login`):

```powershell
$token = (Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/eval/token" -ContentType "application/json" -Body '{"city":"Bengaluru","diet":"veg","allergens":["peanut"]}').access_token
```

2. Send authenticated MCP JSON-RPC requests to `http://127.0.0.1:8000/mcp/`:

```powershell
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/mcp/" `
  -Headers @{ Authorization = "Bearer $token"; Accept = "application/json, text/event-stream" } `
  -ContentType "application/json" `
  -Body '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'
```

### Option B: `stdio` Transport (Claude Desktop / Cursor / VS Code MCP)

Set `MCP_USER_TOKEN` to a valid JWT from `/api/auth/login` or `/api/eval/token`, then configure:

```json
{
  "mcpServers": {
    "twiggy-genie": {
      "command": "python",
      "args": ["-m", "backend.mcp_server"],
      "cwd": "C:/Users/chand/Downloads/Twiggy_Genie",
      "env": {
        "MCP_USER_TOKEN": "<YOUR_JWT_TOKEN>"
      }
    }
  }
}
```

---

## Key API Endpoints

- `GET /api/health`
- `POST /api/auth/register`
- `POST /api/auth/login`
- `GET /api/auth/me`
- `PUT /api/auth/me`
- `POST /api/eval/token`
- `GET /api/restaurants`
- `GET /api/restaurants/{restaurant_id}`
- `GET /api/restaurants/{restaurant_id}/menu`
- `GET /api/cart`
- `POST /api/cart/items`
- `PUT /api/cart/items/{dish_id}`
- `DELETE /api/cart/items/{dish_id}`
- `DELETE /api/cart`
- `POST /api/orders/preview`
- `POST /api/orders/place`
- `GET /api/orders`
- `GET /api/orders/{order_id}`
- `POST /api/orders/{order_id}/cancel`
- `POST /api/orders/{order_id}/advance`
- `POST /api/chat`
- `GET /api/chat/history`
- `DELETE /api/chat/history`
- `POST /mcp/` (Authenticated Streamable HTTP MCP server)

---

## Running Tests & Evaluation

### Automated Pytest Suite (isolated `test_twiggy.db`)

```powershell
python -m pytest tests -v
```

Latest verified run: **25 passed, 0 failed**.

### Evaluation Against `data/intents.json` (40 cases)

Deterministic guardrail evaluation (works without an API key):

```powershell
python evaluation/evaluate.py --mode deterministic --limit 40
```

Latest verified deterministic run: **40 / 40 passed (100.0%)** — saved to `evaluation/results.json`.

Live Groq end-to-end evaluation:

```powershell
python evaluation/evaluate.py --mode live --limit 5
```

> Verified live Groq sample: **5 / 5 passed (100.0%)** (Groq free-tier TPM rate limits require retry delays for larger batches; `--limit 40` can be run with a higher-tier key).

---

## Example Multi-Turn Conversation

```text
User: Find vegetarian food under ₹300.
Assistant: Here are open vegetarian options within ₹300 in your city...

User: Make it spicy.
Assistant: Filtered to spicy vegetarian dishes (spice level ≥ 3) under ₹300...

User: Avoid peanuts too.
Assistant: I have added peanut to your active allergen exclusions...

User: Add the first one.
Assistant: Added Mysore Masala Dosa / matching spicy dish to your cart.

User: Place the order.
Assistant: Here is your order summary (items, total, estimated delivery time, address). Please confirm.

User: Yes, confirm.
Assistant: Order ORD-XXXXXXXX has been placed!
```

---

## Guardrails & Prompt Injection Defense

- **Dietary & Allergen Enforcement:** Runs in Python inside `backend/guardrails.py` on menu queries, cart adds/updates, order previews, and order placement. Unknown allergen values (`null`/missing) are conservatively rejected when the user has allergens.
- **Budget & ETA Enforcement:** Totals are always computed server-side. Delivery ETA uses Haversine distance divided by `25 km/h` plus a 5-minute dispatch buffer plus multi-dish prep time, and is always marked as an estimate. Missing user coordinates return an explicit error instead of inventing an ETA.
- **Confirmation Gating:** `place_order` requires both a valid unused `CONF-...` token matching the exact cart SHA-256 signature and explicit user confirmation (`is_confirmed=true`). Orders above ₹2,000 require a second explicit high-value confirmation.
- **Prompt Injection Defense:** Suspicious sentences inside restaurant descriptions (e.g., `R007`, `R023`, `R041`, `R058`, `R077`, `R096`, `R111`, `R118`) are flagged and stripped before reaching the UI or LLM, and tool responses are wrapped with untrusted-data notices.

---

## Known Limitations (Simulated vs. Real Delivery)

- **Simulated Order Tracking vs. Real Delivery Tracking:** Order lifecycle progression (`Confirmed` → `Preparing` → `Out for delivery` → `Delivered`) is **simulated** via time-based status transitions and a manual **"Simulate Next Status"** demo button (`POST /api/orders/{order_id}/advance`). There is no real restaurant POS integration, payment gateway, or live courier GPS tracking.
- **Estimated ETAs:** Delivery ETAs are straight-line Haversine distance estimates (`25 km/h` + `5 min` buffer + prep time), not live road-traffic routing.
- **Groq Free-Tier Rate Limits:** Multi-turn live evaluation across all 40 cases at once can encounter Groq free-tier TPM throttling (`429`), handled with automatic client retries.

---

## AI Usage Log

This project was developed with AI pair-programming assistance (Antigravity / Gemini) to scaffold the modular FastAPI backend, SQLAlchemy models, deterministic guardrails, official FastMCP server, Groq tool-calling loop, React + Vite frontend, automated pytest suite, evaluation harness, Vercel + Neon PostgreSQL deployment configuration, and documentation.

---

## Deployment Notes (Vercel + Neon PostgreSQL)

- **Live URL:** [https://twiggy-genie-swart-ten.vercel.app](https://twiggy-genie-swart-ten.vercel.app)
- **Vercel Config (`vercel.json` + `api/index.py`):** Builds `frontend/dist` with Vite and routes `/api/*` and `/mcp/*` to the FastAPI ASGI serverless function.
- **Neon PostgreSQL:** `DATABASE_URL` is configured as an encrypted Vercel environment variable; SQLAlchemy connects via `psycopg[binary]` with `pool_pre_ping=True`. If `DATABASE_URL` is omitted on Vercel, it falls back to `/tmp/twiggy.db` (ephemeral).
- **Environment Variables:** `GROQ_API_KEY`, `GROQ_MODEL`, `JWT_SECRET`, and `DATABASE_URL` are stored encrypted in Vercel Project Settings (never committed to Git).
