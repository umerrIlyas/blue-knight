# BlueKnight — Persistent Agent Chat with Criteria Versioning

A focused backend where a user chats with an agent that incrementally builds a
structured **Search Criteria** object. Every chat message is persisted in order, and
every agent edit to the criteria atomically writes a new **immutable version** linked
to the user message that caused it — so you can list, read, and revert the full,
auditable history.

> **Backend:** FastAPI · async SQLAlchemy 2.0 · PostgreSQL · Alembic · Pydantic v2
> **Frontend:** Next.js 15 (App Router, TypeScript) in [`frontend/`](frontend/)

---

## Quick start

You run two processes: the **API** (FastAPI, port 8000) and the **web app** (Next.js,
port 3000). The web app proxies `/api/*` to the API, so the browser makes no
cross-origin calls.

### 1. Database

```bash
# Docker:
docker compose up -d                 # Postgres 16 + a blueknight_test database
# …or local Postgres:
createdb blueknight && createdb blueknight_test
```

### 2. API (terminal 1)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                 # defaults point at the Docker DB

alembic upgrade head                 # apply the single migration
python -m scripts.seed               # 2 orgs × 3 users; prints dev bearer tokens
LLM_MODE=dev uvicorn app.main:app --reload    # API on :8000  ·  docs at /docs
```

> Using local Postgres instead of Docker? Set `DATABASE_URL`,
> `TEST_DATABASE_URL`, and `JWT_SECRET` (see `.env.example`).

### 3. Web app (terminal 2)

```bash
cd frontend
npm install
npm run dev                          # http://localhost:3000  (proxies /api -> :8000)
```

Open **http://localhost:3000**, paste a token from the seed output, click **Use
token**, then **+ New configuration** and start chatting. With `LLM_MODE=dev` the agent
turns a JSON message into a criteria edit — send `{"min_revenue": 5}` to set a field,
`{"industry": null}` to remove one, or plain text for a no-op reply. The right-hand
panels show the current criteria (+`ETag`), the full version history, and let you
**view** any version (with its `diff`) or **revert** to it. Errors like
`409 version_conflict` and `502 llm_unavailable` surface as toasts.

> **Getting 401s?** The token must be minted with the **same `JWT_SECRET`** the API
> runs under. If you set `JWT_SECRET` for `uvicorn`, set the *same* value when running
> `python -m scripts.seed`. With the `.env` defaults both sides match automatically.
> Also remember to click **Use token** after pasting.

> If your API isn't on `:8000`, point the proxy at it: `BACKEND_URL=http://… npm run dev`.

### Run the tests

```bash
pytest                  # 23 tests against a real Postgres (TEST_DATABASE_URL)
```

The suite applies the **real Alembic migration** (cycling `downgrade base` → `upgrade
head` to prove reversibility), truncates between tests, and drives every LLM branch
through a `ScriptedLLMClient`.

### Try it

```bash
TOKEN=...   # copy one from `python -m scripts.seed`
CFG=$(curl -s -XPOST localhost:8000/search-configurations -H "Authorization: Bearer $TOKEN" | jq -r .id)
curl -s -XPOST localhost:8000/$CFG/chat -H "Authorization: Bearer $TOKEN" \
     -H 'Content-Type: application/json' -d '{"content":"set min revenue to 5"}'
curl -si localhost:8000/$CFG/criteria -H "Authorization: Bearer $TOKEN" | grep -i etag
```

*(The default LLM stub returns no patch; tests inject scripted patches to exercise the
criteria-edit path. Swap in a real `LLMClient` for production — see below.)*

> `LLM_MODE` controls the app's LLM client only: `scripted` (default, no patch) or
> `dev` (JSON → patch). Tests always inject their own `ScriptedLLMClient`, so this
> setting never affects them.

---

## API surface

All endpoints require `Authorization: Bearer <jwt>` (the token carries `user_id` +
`org_id`). Org isolation is checked **before any work** → `403`.

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/search-configurations` | Create stub parent + v1 criteria + v1 version, one txn. |
| `POST` | `/{id}/chat` | The atomic chat turn → `{user_message, agent_message, criteria_version_after?}`. |
| `GET`  | `/{id}/chat` | Messages in insertion order; cursor pagination `?cursor=&limit=`. |
| `GET`  | `/{id}/criteria` | Current criteria + version; `ETag: "<version>"`. |
| `GET`  | `/{id}/criteria/versions` | All versions, newest first. |
| `GET`  | `/{id}/criteria/versions/{v}` | Full content of one version. |
| `POST` | `/{id}/criteria/revert/{v}` | Revert to a prior version (writes forward). |

**Status codes:** `200` turn ok · `201` config created · `401` no/invalid token ·
`403` org isolation · `404` missing config/version · `409` version race · `422` bad
body · `502` LLM raised. Errors share one shape:
`{"error": {"code", "message", "request_id"}}`.

---

## Architecture

A pure JSON API (FastAPI) with a separate Next.js client. The browser talks only to
the Next app, which proxies `/api/*` to the API (a Next *rewrite*), so there are no
cross-origin requests; CORS is configured as a fallback for direct API calls.

```
Next.js (frontend/)  ──/api/* rewrite──▶  FastAPI
   app/ · components/ · lib/                 │
                                             ▼
routers/  FastAPI + Pydantic only  ──▶  services/  (transaction boundaries)  ──▶  repository/  (SQLAlchemy)
                                              │
core/  config · db · errors · logging · request_id · security · merge_patch
llm/   LLMClient Protocol + ScriptedLLMClient + DevPatchLLMClient   models/   ORM + enums
```

The backend layering rule holds: **routers never import SQLAlchemy** and no
provider-specific LLM code reaches routers or services.

### The atomic chat turn (the core — `app/services/chat_service.py`)

`POST /{id}/chat` runs as **two independent transactions** with the LLM call between:

1. **T1** — insert the `user` message and **commit immediately**.
2. *(no transaction held)* — call `LLMClient.call(...)`.
3. Branch on the result:
   - **raises** → `502`; nothing else written.
   - **`patch is None`** → one `agent` message (`applied_criteria_patch=false`), `200`.
   - **`patch`** → **T2**, one transaction:
     `UPDATE criterias SET version = version + 1 WHERE id = ? AND version = $prev`
     (returns 0 rows if someone raced us → rollback → `409`), then the immutable
     `criteria_versions` row **and** the `agent` message commit together.

### The four invariants

1. **User message always persists** — committed in T1, survives an LLM failure.
2. **Agent reply + version row are atomic** — written in the same T2 transaction.
3. **Versions are dense & monotonic** (`1,2,3,…`) — the version-predicate `UPDATE`
   plus `UNIQUE(criteria_id, version)`.
4. **`criterias.version == MAX(criteria_versions.version)`** — both advance inside T2.

Each invariant has a dedicated test in `tests/test_chat_turn.py` /
`tests/test_concurrency.py`.

### Revert (`app/services/criteria_service.py`)

One transaction that **writes forward**: append a `manual_revert` version whose
content equals the target, repoint `criterias`, and log a `system` chat message.
History is append-only — a prior version is never deleted or mutated.

### Observability

- **`X-Request-ID`** middleware backed by a `ContextVar`; generated if absent, echoed
  on the response, and passed into `LLMClient.call(request_id=…)`.
- **Structured JSON logs**: one `chat.turn` line per turn and one `criteria.revert`
  per revert, each carrying the request id.
- The `criteria_versions` table **is** the audit log: who, when, what changed (`diff`),
  and the causing message.

### Swapping in a real LLM

Implement `app/llm/protocol.py::LLMClient` (e.g. an Anthropic-backed client) and
override the `get_llm_client` dependency. No router or service changes.

---

## Design note (technical decisions)

**Two transactions, one version predicate, four invariants.** The user message commits
on its own so it survives any LLM failure (Invariant 1). The criteria pointer advances
only via `UPDATE … WHERE version = $prev` — optimistic concurrency with no row locks;
a lost race matches zero rows and becomes a clean `409` (Invariants 3/4). The version
row and agent reply share T2, so they are all-or-nothing (Invariant 2). Services own
transactions explicitly (via the session factory) rather than a request-scoped
"one txn per request", which is what makes two independent transactions in one request
possible.

**Spec ambiguities, resolved:**
- `chat_role` → **`user | agent | system`** (the ERD label says "assistant", but the
  prose and the atomic-turn SQL use `agent`).
- `criteria_version_source` → **`initial | agent_edit | manual_revert`** (per §3.3/§5/§7;
  the ERD legend disagrees).
- **JWT** issuance is out of scope: we only *verify* an HS256 token carrying
  `user_id`/`org_id`; `scripts/seed.py` mints dev tokens.

**Trade-offs:** Migrations run synchronously (psycopg2) while the app uses asyncpg —
one `DATABASE_URL` drives both, translated in `alembic/env.py`. The `409` path is the
correct behaviour under contention rather than blocking locks; clients retry. ETag is
emitted but conditional requests (`If-None-Match` → `304`) are not yet honoured.

**Future improvements:** real provider client + token streaming (SSE); `If-None-Match`
support; keyset pagination metadata in headers; a partial unique index or generated
column to assert Invariant 4 at the DB level; `created_at`-tiebreak ordering only if
ids ever stop being monotonic (they don't with BIGSERIAL).

---

## Project layout

```
app/
  main.py                 # app factory: middleware, handlers, routers
  deps.py                 # DI: auth + org-isolation guard, session factory, LLM client
  core/                   # config, db, errors, logging, request_id, security, merge_patch
  models/                 # ORM models + enums (mirror the migration)
  schemas/                # Pydantic DTOs
  repository/             # SQLAlchemy data access (no business logic)
  services/               # config / chat (atomic turn) / criteria (revert + reads)
  llm/                    # LLMClient Protocol + ScriptedLLMClient + DevPatchLLMClient
  routers/                # search_configs, chat, criteria
frontend/                 # Next.js 15 client (App Router, TypeScript)
  app/                    # layout + page (orchestrates state & data fetching)
  components/             # ChatPanel, CriteriaPanel, VersionsPanel, Toast
  lib/                    # typed API client + shared types
  next.config.mjs         # /api/* rewrite -> FastAPI backend
alembic/versions/0001_initial.py   # the single, reversible, idempotent migration
scripts/seed.py           # seed orgs/users, print dev JWTs
tests/                    # pytest against a real Postgres
docker-compose.yml · alembic.ini · .env.example · requirements.txt
```
