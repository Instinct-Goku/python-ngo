# Architecture Design — Phase 2

**Product:** NGO Donation & Event Management System  
**Status:** Draft — pending approval  
**Prerequisite:** PRD v1.0 approved, with open decisions D1–D12 frozen as recommended.

---

## 1. Frozen decisions (from PRD Section 15)

| ID | Decision |
|----|----------|
| D1 | `POST /payments` is **CLIENT only**. ADMIN views and reports only. |
| D2 | `/api/v1/users*` is **ADMIN only**. CLIENT self-profile via `GET/PUT /api/v1/auth/me`. |
| D3 | `event_type` is a **closed enum**. |
| D4 | CLIENT cannot see `DRAFT` events; `PUBLISHED`, `CANCELLED`, `COMPLETED` are visible. |
| D5 | Event delete returns **204 No Content**. |
| D6 | Receipt format `NGR-YYYYMMDD-<12 hex>` + unique constraint + bounded retry. No extra table. |
| D7 | Store timestamps **UTC**; receipt display **Asia/Kolkata**. |
| D8 | **Access JWT only** (no refresh token table or flow). |
| D9 | If no ADMIN exists at startup, bootstrap from env credentials. |
| D10 | Event APIs require authentication. |
| D11 | No user-delete API; deactivate only. |
| D12 | List envelope: `items`, `page`, `page_size`, `total`. |

---

## 2. Architectural style

**Layered, synchronous FastAPI** with **direct Psycopg 3 SQL** (no ORM).

```
HTTP request
  → API router (validation, status codes)
    → Service (business rules, transactions)
      → Repository (parameterized SQL)
        → PostgreSQL (pool)
  ← DTO / Pydantic response
```

| Layer | Package | Responsibility |
|-------|---------|----------------|
| Transport | `app/api/v1/` | Routes, HTTP mapping, auth dependencies |
| Domain/application | `app/services/` | Use cases, authorization object rules, receipt numbers |
| Persistence | `app/repositories/` | SQL only; no HTTP knowledge |
| Contracts | `app/schemas/` | Pydantic request/response models |
| Cross-cutting | `app/core/` | Config, security, permissions, exceptions |
| Infrastructure | `app/database/` | Pool, migrations |
| Utilities | `app/utils/` | Structured logger |

**Rules:**

- Routers do not execute SQL.
- Repositories do not import FastAPI or hash passwords (except receiving already-hashed values).
- Services own transactions: `with conn.transaction():`.
- One connection per request, borrowed from the pool (FastAPI dependency).

---

## 3. Runtime and process model

- **Python 3.12** process, **sync** route handlers.
- **Psycopg 3 ConnectionPool** created at startup, closed at shutdown.
- **JWT** is stateless; no session table.
- **Authoritative identity** is loaded from `users` on every authenticated request (`id`, `role`, `is_active`), not trusted solely from JWT claims.
- Horizontal scale: add app instances behind a load balancer; all share PostgreSQL. v1 Compose: one API container + one Postgres container.

---

## 4. Request lifecycle

### 4.1 Public register

1. Validate body (no `role` field, or ignore if present).
2. Hash password (Argon2).
3. Insert `users` with `role = CLIENT`.
4. Unique email violation → 409.

### 4.2 Login

1. Select user by email.
2. If missing, inactive, or Argon2 verify fails → 401 generic.
3. Issue JWT (`sub`, `exp`, `iat`; `role` optional convenience claim).

### 4.3 Authenticated request

1. Parse `Authorization: Bearer`.
2. Validate signature and expiry.
3. Load user by `sub`.
4. If missing or `is_active = false` → 401.
5. Role guard (`require_admin` / `require_client`) → 403 if wrong role.
6. Service + repository.

### 4.4 Create donation (CLIENT)

1. `require_client`.
2. Validate amount, category, method.
3. `user_id = current_user.id` (never from body).
4. Transaction: generate receipt number, insert `payments`, retry on unique violation (max 5).
5. Return payment DTO.

### 4.5 Receipt PDF

1. Load payment by id.
2. If not found, or CLIENT and `payment.user_id != current_user.id` → 404.
3. Join donor from `users`.
4. Render PDF in memory; return `application/pdf`.

---

## 5. Connection pooling and transactions

- Pool config from env: `DB_POOL_MIN`, `DB_POOL_MAX`, `DB_POOL_TIMEOUT` (seconds to wait for a connection).
- `app/database/pool.py` opens a Psycopg 3 `ConnectionPool` in the FastAPI lifespan and closes it on shutdown. Autocommit is off. Startup runs `SELECT 1` before serving.
- `app/api/deps.py` `get_db` borrows a connection per request and returns it to the pool. An open transaction is rolled back on return.
- Writes use `with conn.transaction():`. Single-statement reads do not add another transaction.
- Apply `docs/schema.sql` with `python -m app.database.migrate`. API startup does not migrate, so the runtime role does not need to create extensions. The command is a no-op once `users`, `payments`, and `events` all exist. A partial schema is an error.

---

## 6. Security architecture

| Concern | Approach |
|---------|----------|
| Passwords | Argon2 hashes in `password_hash` |
| Tokens | HS256 JWT, secret from env, expiry from env |
| RBAC | Route-level dependencies + object-level checks in services |
| SQL injection | Bound parameters only |
| Admin creation | Bootstrap env, not register |
| Secrets | `.env` / Compose secrets; never in source |
| PDF / PII | Same object-level rules as payment GET |

---

## 7. Error handling

Central handlers in `app/core/exceptions.py` (implemented in later phases):

- `AppError` with `code`, `message`, `http_status`
- Map `IntegrityError` unique email → 409
- Map not found → 404
- Unhandled → 500 with generic message; details in logs only

---

## 8. Configuration (logical)

| Variable | Purpose |
|----------|---------|
| `APP_NAME` / `NGO_NAME` | Branding on receipts |
| `DATABASE_URL` | Postgres DSN |
| `JWT_SECRET` | Signing key |
| `JWT_ALGORITHM` | Default HS256 |
| `JWT_EXPIRE_MINUTES` | Access token lifetime |
| `ADMIN_BOOTSTRAP_EMAIL` | First admin |
| `ADMIN_BOOTSTRAP_PASSWORD` | First admin |
| `DISPLAY_TIMEZONE` | `Asia/Kolkata` |
| `CORS_ORIGINS` | Browser origins |

---

## 9. Package layout (Phase 4)

```
app/
  main.py                 # FastAPI app (Phase 5)
  api/deps.py
  api/v1/                 # router, auth, users, payments, events
  core/                   # config, security, exceptions
  database/pool.py        # Psycopg pool (Phase 5); DDL is docs/schema.sql
  repositories/           # users, payments, events
  schemas/                # common, auth, users, payments, events
  services/               # auth, users, payments, receipts, events
  utils/logging.py
tests/unit/
tests/integration/
```

Phase 4 creates these modules as placeholders. Behavior lands in Phases 5–9. Cursor rules live in `.cursor/rules/`.

---

## 10. What is not in this design

- Extra business tables
- ORM
- Async DB drivers
- Payment gateways
- Donation status workflow
- Refresh tokens
- Message queues

SQL DDL is in `docs/schema.sql`.
