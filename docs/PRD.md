# Product Requirements Document (PRD)

**Product:** NGO Donation & Event Management System  
**Document type:** Phase 1 — Requirements (no implementation)  
**Version:** 1.0  
**Status:** Draft — pending stakeholder approval  
**Date:** 2026-12-14  
**Owner:** Backend architecture (FastAPI)  
**Audience:** Product owner, backend engineers, QA

---

## 1. Project overview

### 1.1 Product name

NGO Donation & Event Management System

### 1.2 Summary

A backend-first, enterprise-structured application that lets NGO clients register, manage a profile, record donation declarations, obtain donation acknowledgment receipts, and view NGO events. Administrators manage users, donation records, donation reports, and events.

The system **records donation declarations** submitted by authenticated clients. It does **not** process online payments, integrate payment gateways, or verify bank/UPI/cheque settlement independently.

### 1.3 In scope (v1)

- Two roles only: `ADMIN` and `CLIENT`
- Authentication and user management
- Donation record submission and listing
- Donation acknowledgment PDF receipts
- Event CRUD (admin) and public/client event viewing
- PostgreSQL persistence via Psycopg 3 (no ORM)
- JWT authentication, Argon2 password hashing
- Docker Compose local run
- Pytest coverage for auth, authorization, donations, events
- OpenAPI / Swagger documentation

### 1.4 Explicitly out of scope (v1)

| Item | Reason |
|------|--------|
| Additional business tables beyond `users`, `payments`, `events` | Approved schema is three tables only |
| Donation approval / rejection / pending / confirmed status | Business rule: save on submit |
| Payment gateway (Razorpay, Stripe, or any other) | Declarations only |
| Actual fund capture or settlement | Not a payment processor |
| Client self-promotion to ADMIN | Security |
| Public admin registration | Admins are provisioned securely |
| SQLAlchemy or any ORM | Direct Psycopg 3 only |
| Email/SMS notifications, OTP, social login | Not specified |
| Multi-NGO / tenant isolation | Single NGO instance |
| File storage for event images | Not specified |
| Frontend SPA | Backend primary; Swagger is the UI for v1 |
| Soft-delete tables or audit log tables | Would be extra tables; not approved |
| Recurring donations, pledges, tax certificates (80G) | Not specified |

Any expansion of tables, roles, or workflows requires explicit written approval.

---

## 2. Project objectives

1. Provide a **simple, maintainable, secure, scalable** backend for NGO donation records and event information.
2. Enforce **role-based access** at the API layer for ADMIN vs CLIENT.
3. Persist donation records **immediately** on valid submit, with a **unique receipt number** under concurrency.
4. Issue a **Donation Acknowledgment Receipt** (PDF) that does not claim independent payment verification.
5. Keep architecture layered: routes → services → repositories → SQL.
6. Make the system runnable locally via Docker Compose and testable via Pytest.

### 2.1 Success metrics (v1)

- All specified `/api/v1/` endpoints exist and match contracts (Phase 3).
- No password hashes in API responses.
- Clients cannot access other clients’ donations or receipts.
- Receipt numbers remain unique under concurrent inserts.
- Test suite covers the scenarios listed in Section 12 and can be run in CI/local.

---

## 3. Personas and user roles

### 3.1 CLIENT

A donor or community member. Registers publicly. Can manage own profile, submit donation declarations, view own history and receipts, and view published/upcoming/past events.

### 3.2 ADMIN

An NGO staff operator. **Not** created via public registration. Provisioned through a secure bootstrap path (environment-driven seed or one-time CLI/SQL — to be specified in architecture, still using only the `users` table). Can manage users, view all donations and reports, manage events.

### 3.3 Unauthenticated visitor

Can register and log in. Cannot access protected resources. Event listing for unauthenticated users is **not** in the stated API list; v1 assumes event reads require authentication unless Phase 3 explicitly opens GET events as public. **Recommendation for approval:** event list/detail for CLIENT role only (authenticated). Unauthenticated users get 401 on event and payment routes.

---

## 4. Functional requirements

IDs use `FR-` for traceability into tests and API contracts.

### 4.1 Authentication and identity

| ID | Requirement |
|----|-------------|
| FR-AUTH-01 | A visitor can register with full name, email, phone, and password. |
| FR-AUTH-02 | Registration **always** sets `role = CLIENT`. Request body must not be able to set ADMIN. |
| FR-AUTH-03 | Email is unique; duplicate registration returns a conflict error. |
| FR-AUTH-04 | Passwords are hashed with Argon2 before storage. Plain text is never stored. |
| FR-AUTH-05 | A user can log in with email and password and receive a JWT. |
| FR-AUTH-06 | Inactive users (`is_active = false`) cannot log in. |
| FR-AUTH-07 | Invalid credentials return a generic authentication failure (no user enumeration beyond existing unique-email on register). |
| FR-AUTH-08 | Authenticated user can retrieve own profile (`GET /auth/me`). |
| FR-AUTH-09 | Authenticated user can change password (current password + new password). |
| FR-AUTH-10 | JWT is validated on protected routes via reusable FastAPI dependencies. |
| FR-AUTH-11 | Invalid, expired, or malformed JWT yields 401. |
| FR-AUTH-12 | Admin accounts are created only via secure provisioning, not public register. |

### 4.2 User profile and admin user management

| ID | Requirement |
|----|-------------|
| FR-USR-01 | Authenticated user can update own profile (name, phone; email change policy: **recommend allow unique email update for self and admin**). |
| FR-USR-02 | `password_hash` is never returned in any response. |
| FR-USR-03 | ADMIN can list users with pagination and basic filters (role, is_active, search by email/name). |
| FR-USR-04 | ADMIN can get a user by id. |
| FR-USR-05 | ADMIN can update user profile fields (not password via this endpoint). |
| FR-USR-06 | ADMIN can activate or deactivate a user (`PATCH .../status`). |
| FR-USR-07 | CLIENT cannot list all users, get another user by id, update another user, or change account status. |
| FR-USR-08 | A CLIENT updating `PUT /users/{id}` may succeed **only** when `{id}` is self; otherwise 403. **Recommend:** profile self-service primarily via `/auth/me` + a dedicated profile update if needed; `PUT /users/{id}` remains admin-oriented with optional self-update. **Decision requested in Section 15.** |
| FR-USR-09 | Deactivating a user does not delete donation or event history. |

### 4.3 Donations (payments)

| ID | Requirement |
|----|-------------|
| FR-PAY-01 | Authenticated CLIENT submits a donation declaration; record is inserted immediately (no approval workflow). |
| FR-PAY-02 | `user_id` is taken **only** from the JWT, never from the client body. |
| FR-PAY-03 | Amount must be a positive monetary value (see validation rules). |
| FR-PAY-04 | `donation_type` must be one of the approved categories. |
| FR-PAY-05 | `payment_method` must be one of the approved methods. |
| FR-PAY-06 | `transaction_reference` and `remarks` are optional. |
| FR-PAY-07 | System generates a unique `receipt_number` at insert time, safe under concurrency. |
| FR-PAY-08 | Response includes donation details and receipt number. |
| FR-PAY-09 | CLIENT can list **own** donations (`GET /payments/my`) with pagination. |
| FR-PAY-10 | ADMIN can list **all** donations (`GET /payments`) with pagination and filters. |
| FR-PAY-11 | CLIENT can get own donation by id; ADMIN can get any; other clients get 404 or 403 (recommend 404 to avoid existence leak). |
| FR-PAY-12 | Owner or ADMIN can download PDF receipt. |
| FR-PAY-13 | ADMIN can view donation summary reports. |
| FR-PAY-14 | ADMIN cannot be required to approve donations; there is no status field on payments. |
| FR-PAY-15 | No payment gateway calls. |

**Donation categories (closed set):**

- General Donation
- Food Distribution
- Education Support
- Medical Support
- Festival Donation
- Other

**Payment methods (closed set):**

- Cash
- UPI
- Bank Transfer
- Cheque
- Other

### 4.4 Events

| ID | Requirement |
|----|-------------|
| FR-EVT-01 | ADMIN can create an event with title, description, type, location, start/end, status. |
| FR-EVT-02 | `end_date` must be greater than or equal to `start_date`. |
| FR-EVT-03 | ADMIN can update an event. |
| FR-EVT-04 | ADMIN can delete an event (hard delete on the `events` table; no extra archive table). |
| FR-EVT-05 | ADMIN can set publication-related status: at minimum Publish, Cancel, Complete (see status enum). |
| FR-EVT-06 | ADMIN can list all events regardless of status. |
| FR-EVT-07 | CLIENT can list published events. |
| FR-EVT-08 | CLIENT can list upcoming published events (`GET /events/upcoming`). |
| FR-EVT-09 | CLIENT can view past published events (via list filter, not a separate unlisted route). |
| FR-EVT-10 | CLIENT can view a single event if it is published (or cancelled/completed if still considered visible — **recommend:** CLIENT sees `PUBLISHED`, `CANCELLED`, `COMPLETED`; not `DRAFT`). |
| FR-EVT-11 | CLIENT cannot create, update, or delete events. |
| FR-EVT-12 | `created_by` is set from the authenticated ADMIN JWT. |

### 4.5 Receipts

| ID | Requirement |
|----|-------------|
| FR-RCP-01 | After successful donation insert, a receipt number is assigned and stored on the payment row. |
| FR-RCP-02 | PDF titled/labelled **Donation Acknowledgment Receipt**. |
| FR-RCP-03 | PDF contains: NGO name, receipt number, donor name, donor contact, amount, category, payment method, transaction reference if any, donation date, acknowledgment statement. |
| FR-RCP-04 | Acknowledgment statement must **not** claim independent bank or gateway verification. |
| FR-RCP-05 | Receipt access: payment owner and ADMIN only. |
| FR-RCP-06 | Receipts are generated on demand (or cached in memory for the response); **no extra receipt table or file-store table**. |

### 4.6 Cross-cutting API behavior

| ID | Requirement |
|----|-------------|
| FR-API-01 | All business APIs are under `/api/v1/`. |
| FR-API-02 | Consistent envelope or consistent error shape (see Section 8). |
| FR-API-03 | Pagination on list endpoints. |
| FR-API-04 | Filtering on list endpoints where specified. |
| FR-API-05 | OpenAPI/Swagger generated by FastAPI. |
| FR-API-06 | Centralized exception handling and HTTP status mapping. |

---

## 5. Non-functional requirements

| ID | Category | Requirement |
|----|----------|-------------|
| NFR-01 | Stack | Python 3.12, FastAPI, PostgreSQL, Psycopg 3, Pydantic, JWT, Argon2, Pytest, Docker |
| NFR-02 | Data access | Psycopg 3 only; no SQLAlchemy; no ORM |
| NFR-03 | Concurrency model | **Synchronous** FastAPI endpoints with Psycopg connection pooling (initial delivery) |
| NFR-04 | SQL safety | Parameterized queries only |
| NFR-05 | Transactions | Multi-statement writes use transactions |
| NFR-06 | Time | All timestamps stored as `TIMESTAMPTZ` in UTC |
| NFR-07 | Money | `NUMERIC(12,2)`; never float for amounts |
| NFR-08 | Secrets | No hardcoded secrets; environment-based config |
| NFR-09 | Logging | Structured logging; no passwords or tokens in logs |
| NFR-10 | Style | PEP 8, type hints, layered architecture, DI |
| NFR-11 | Docs | README, `.env.example`, Docker, API docs |
| NFR-12 | Scalability (v1) | Connection pooling; pagination; indexes on hot columns; stateless JWT |
| NFR-13 | Maintainability | Routes, services, repositories separated |
| NFR-14 | Performance (guidance) | List endpoints paginated; default page size 20, max 100 |
| NFR-15 | Availability | Single-instance app + Postgres via Compose is sufficient for v1 |

---

## 6. User roles and permissions matrix

| Capability | Unauthenticated | CLIENT | ADMIN |
|------------|-----------------|--------|-------|
| Register | Yes | — | — |
| Login | Yes | Yes | Yes |
| Get own profile (`/auth/me`) | No | Yes | Yes |
| Change own password | No | Yes | Yes |
| Update own profile | No | Yes | Yes |
| List all users | No | No | Yes |
| Get user by id | No | Self only (if allowed) / No | Yes |
| Update user by id | No | Self only (pending decision) | Yes |
| Activate/deactivate user | No | No | Yes |
| Assign ADMIN via API | No | No | **No in v1** (provisioning only) unless later approved |
| Submit donation | No | Yes | **Recommend: No** (admin is operator, not donor via this flow) — see Section 15 |
| List own donations | No | Yes | N/A (use all) |
| List all donations | No | No | Yes |
| Get donation by id | No | Own only | Any |
| Download receipt | No | Own only | Any |
| Donation summary report | No | No | Yes |
| Create/update/delete event | No | No | Yes |
| Change event status (publish/cancel/complete) | No | No | Yes |
| List all events (including draft) | No | No | Yes |
| List published / upcoming / past events | No | Yes | Yes |
| Get event detail | No | Non-draft (recommended) | Any |

**Hard rules:**

- Public registration → `CLIENT` only.
- Never accept `role` from client registration/profile update to become ADMIN.
- Never accept `user_id` from CLIENT donation body.

---

## 7. Database requirements

### 7.1 Constraint: three business tables only

Approved tables: `users`, `payments`, `events`.  
No extra business tables (receipts, audit, roles, event_attendees, donation_status, etc.) without explicit approval.

Schema migrations may exist as SQL files; they are not additional business tables.

### 7.2 Table: `users`

| Column | Type | Constraints |
|--------|------|-------------|
| id | UUID | PK, default `gen_random_uuid()` |
| full_name | VARCHAR(150) | NOT NULL |
| email | VARCHAR(255) | NOT NULL, UNIQUE |
| phone | VARCHAR(20) | NOT NULL |
| password_hash | TEXT | NOT NULL |
| role | VARCHAR(20) | NOT NULL, CHECK (`ADMIN` \| `CLIENT`) |
| is_active | BOOLEAN | NOT NULL, default TRUE |
| created_at | TIMESTAMPTZ | NOT NULL, default `NOW()` (UTC) |
| updated_at | TIMESTAMPTZ | NOT NULL, default `NOW()` |

**Indexes:** unique on `email`; index on `role`; index on `is_active`.

### 7.3 Table: `payments`

| Column | Type | Constraints |
|--------|------|-------------|
| id | UUID | PK |
| receipt_number | VARCHAR(50) | NOT NULL, UNIQUE |
| user_id | UUID | NOT NULL, FK → `users(id)` |
| amount | NUMERIC(12,2) | NOT NULL, CHECK `amount > 0` |
| donation_type | VARCHAR(50) | NOT NULL, CHECK against category set |
| payment_method | VARCHAR(30) | NOT NULL, CHECK against method set |
| transaction_reference | VARCHAR(150) | NULL |
| remarks | TEXT | NULL |
| created_at | TIMESTAMPTZ | NOT NULL, default `NOW()` |

**No** `status`, `approved_by`, or `verified` columns.

**Indexes:** unique on `receipt_number`; index on `user_id`; index on `created_at`; index on `donation_type`.

**FK behavior:** `ON DELETE RESTRICT` (do not cascade-delete donations if a user row were removed; v1 has no user delete API).

### 7.4 Table: `events`

| Column | Type | Constraints |
|--------|------|-------------|
| id | UUID | PK |
| title | VARCHAR(200) | NOT NULL |
| description | TEXT | NOT NULL |
| event_type | VARCHAR(50) | NOT NULL |
| location | VARCHAR(255) | NOT NULL |
| start_date | TIMESTAMPTZ | NOT NULL |
| end_date | TIMESTAMPTZ | NOT NULL |
| status | VARCHAR(20) | NOT NULL, CHECK enum |
| created_by | UUID | NOT NULL, FK → `users(id)` |
| created_at | TIMESTAMPTZ | NOT NULL |
| updated_at | TIMESTAMPTZ | NOT NULL |

**Check:** `end_date >= start_date`.

**Indexes:** `status`, `start_date`, `created_by`.

### 7.5 Proposed event status values (for approval)

| Status | Meaning | CLIENT visible |
|--------|---------|----------------|
| `DRAFT` | Created, not published | No |
| `PUBLISHED` | Visible program | Yes |
| `CANCELLED` | Called off | Yes (recommended) |
| `COMPLETED` | Finished | Yes (recommended) |

### 7.6 Proposed event_type values (for approval)

Closed set recommended for validation:

- Community Program
- Fundraiser
- Volunteer Drive
- Awareness Campaign
- Festival
- Other

If a free-text `event_type` is preferred, that is a Phase 3 decision.

### 7.7 Receipt number generation (logical, not extra table)

**Goal:** unique under concurrent inserts.

**Recommended algorithm:**

- Format: `NGR-{YYYYMMDD}-{12 hex chars}` or `NGR-{YYYY}-{zero-padded sequence}`  
- Uniqueness enforced by `UNIQUE` on `receipt_number`.  
- Generation inside the insert transaction.  
- On unique violation, retry with a new candidate (bounded retries).  
- Prefer UUID-entropy suffix over a separate sequence table (avoids a fourth table).  
- Optional: PostgreSQL sequence **object** (not a business table) if a monotonic number is required — **seek approval** if used.

### 7.8 Access patterns

- Parameterized SQL only.
- Connection pool (Psycopg `ConnectionPool`).
- Transactions for: register; donation insert + receipt number; event mutations.

---

## 8. API requirements

Base path: `/api/v1`

### 8.1 Authentication

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/auth/register` | Public | Register CLIENT |
| POST | `/auth/login` | Public | Issue JWT |
| GET | `/auth/me` | Any authenticated | Current user |
| POST | `/auth/change-password` | Any authenticated | Change password |

### 8.2 Users

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/users` | ADMIN | Paginated list |
| GET | `/users/{id}` | ADMIN (CLIENT self TBD) | User detail |
| PUT | `/users/{id}` | ADMIN (CLIENT self TBD) | Update profile fields |
| PATCH | `/users/{id}/status` | ADMIN | Activate / deactivate |

### 8.3 Payments

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/payments` | CLIENT | Create donation record |
| GET | `/payments` | ADMIN | All donations, filters |
| GET | `/payments/my` | CLIENT | Own donations |
| GET | `/payments/reports/summary` | ADMIN | Aggregates |
| GET | `/payments/{id}` | Owner or ADMIN | Detail |
| GET | `/payments/{id}/receipt` | Owner or ADMIN | PDF |

**Routing note:** Static paths (`/my`, `/reports/summary`) must be registered **before** `/{id}` to avoid path capture.

### 8.4 Events

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/events` | ADMIN | Create |
| GET | `/events` | ADMIN: all; CLIENT: published (+ cancelled/completed per decision) | List + filters |
| GET | `/events/upcoming` | CLIENT or any authenticated | Upcoming published |
| GET | `/events/{id}` | ADMIN any; CLIENT non-draft | Detail |
| PUT | `/events/{id}` | ADMIN | Update |
| DELETE | `/events/{id}` | ADMIN | Delete |

Register `/upcoming` before `/{id}`.

### 8.5 HTTP status codes (standard)

| Situation | Status |
|-----------|--------|
| Create success | 201 |
| Read/update success | 200 |
| Delete success | 204 or 200 with message (recommend **204**) |
| Validation error | 422 (Pydantic) or 400 |
| Unauthenticated | 401 |
| Authenticated but forbidden | 403 |
| Not found | 404 |
| Duplicate email / receipt | 409 |
| Inactive login | 403 or 401 (recommend **401** with generic message) |

### 8.6 Pagination

Query parameters:

- `page` (int, default 1, min 1)
- `page_size` (int, default 20, max 100)

List payload (proposed):

```json
{
  "items": [],
  "page": 1,
  "page_size": 20,
  "total": 0
}
```

### 8.7 Error shape (proposed)

```json
{
  "error": {
    "code": "DONATION_AMOUNT_INVALID",
    "message": "Amount must be greater than zero.",
    "details": {}
  }
}
```

### 8.8 Filters (proposed)

**Users:** `role`, `is_active`, `q` (name/email).  
**Payments:** `donation_type`, `payment_method`, `date_from`, `date_to`, `user_id` (admin only).  
**Events:** `status`, `event_type`, `date_from`, `date_to`.  
**Upcoming:** `start_date > now()` (UTC) and `status = PUBLISHED`.

### 8.9 PDF response

`GET /payments/{id}/receipt` returns `application/pdf` with `Content-Disposition: attachment; filename="{receipt_number}.pdf"`.

---

## 9. Donation workflow

```
CLIENT (JWT)
    → Validate body (amount, category, method, optional fields)
    → Ignore/forbid user_id in body
    → Set user_id from token
    → BEGIN transaction
        → Generate receipt_number
        → INSERT payments
        → On unique conflict, retry receipt_number (bounded)
    → COMMIT
    → Return payment DTO + receipt_number
    → CLIENT may GET receipt PDF later
```

**There is no:** pending state, admin confirm, gateway webhook, or verification API.

ADMIN may **view and report** only; ADMIN does not approve.

---

## 10. Receipt workflow

1. Payment row exists with unique `receipt_number`.
2. Authorized caller requests PDF.
3. Load payment + donor user (join; still only two tables).
4. Render PDF with NGO branding from configuration (`NGO_NAME`, address optional in config only — not extra tables).
5. Include acknowledgment statement, for example:

   > This Donation Acknowledgment Receipt confirms that the NGO has recorded the donor’s declared contribution in its records. It is not proof of independent verification by a bank, UPI provider, or payment gateway.

6. Stream PDF; do not persist a receipts table.

**PDF fields:**

- NGO name (config)
- Document title: Donation Acknowledgment Receipt
- Receipt number
- Donor full name
- Donor email and phone
- Amount (formatted, 2 decimal places)
- Donation category
- Reported payment method
- Transaction reference (or “—” if null)
- Donation date (UTC, displayed in a documented timezone — recommend Asia/Kolkata for display, store UTC)
- Acknowledgment statement
- Generated-at timestamp

---

## 11. Event management workflow

### 11.1 Admin create/update

- Validate required fields and `end_date >= start_date`.
- Set `created_by` from JWT on create.
- Set `updated_at` on update.
- Status transitions (recommended):

  - `DRAFT` → `PUBLISHED`
  - `PUBLISHED` → `CANCELLED` | `COMPLETED` | `DRAFT` (unpublish)
  - `CANCELLED` / `COMPLETED` → further edits allowed for ADMIN (no extra workflow engine)

### 11.2 Client view

- Upcoming: `status = PUBLISHED` AND `start_date > now()`.
- Past: `status IN (PUBLISHED, COMPLETED)` AND `end_date < now()` (filter on list).
- Detail: hide `DRAFT` from CLIENT (404).

### 11.3 Delete

Hard delete by ADMIN. Events have no child business tables, so no FK from payments.

---

## 12. Security requirements

| ID | Requirement |
|----|-------------|
| SEC-01 | Argon2 password hashing |
| SEC-02 | JWT access tokens; secret and algorithm from env; expiry configured |
| SEC-03 | Reusable `get_current_user` and `require_admin` / `require_client` dependencies |
| SEC-04 | Parameterized SQL; no string-interpolated queries |
| SEC-05 | Never return `password_hash` |
| SEC-06 | Never log secrets, passwords, or raw tokens |
| SEC-07 | CORS and allowed origins from env |
| SEC-08 | Registration cannot set ADMIN |
| SEC-09 | Object-level authorization on payments and receipts |
| SEC-10 | Inactive users cannot use a still-valid JWT (**recommend:** check `is_active` on every request) |
| SEC-11 | Admin bootstrap via env (`ADMIN_BOOTSTRAP_EMAIL` / password) or SQL seed — not public API |
| SEC-12 | HTTPS in production (documented); Compose may use HTTP locally |
| SEC-13 | Rate limiting is **out of scope** unless approved (note as future) |
| SEC-14 | Pydantic validation on all inputs; UUID path params validated |
| SEC-15 | Least privilege DB user in Compose (app user not superuser) — recommended |

**JWT claims (proposed):** `sub` (user id), `role`, `exp`, `iat`. Role in token is convenience; **authoritative role is loaded from DB** on each request to allow deactivation and role correctness.

---

## 13. Testing requirements

Framework: Pytest. Mix of unit (services, receipt numbering, validators) and integration (API + Postgres).

### 13.1 Authentication

- Successful registration
- Duplicate email
- Successful login
- Invalid credentials
- Invalid JWT
- Inactive account login

### 13.2 Authorization

- Admin access to admin routes
- Client access to client routes
- Client forbidden on admin endpoints
- Cross-user donation/receipt access denied

### 13.3 Donations

- Successful submission
- Invalid amount
- Invalid category
- Unique receipt generation (including concurrent if feasible)
- Donation history scoped to owner
- Receipt PDF generation (content-type and required fields)
- Unauthorized receipt access

### 13.4 Events

- Create / update / delete
- Listing
- Upcoming filter
- Invalid date ranges

### 13.5 Test reporting

Phase 9 will run the suite and report **actual** pass/fail counts. Failures must be reported honestly.

---

## 14. Acceptance criteria

The v1 backend is accepted when:

1. Only `users`, `payments`, and `events` exist as business tables, matching the approved columns and constraints.
2. Public registration creates `CLIENT` only; no API allows CLIENT → ADMIN.
3. Login issues JWT; protected routes reject invalid tokens; inactive users cannot authenticate or remain authorized.
4. CLIENT can CRUD-profile (self), submit donations, list own donations, download own receipt PDF.
5. Donation insert has no approval state; amount/category/method validated; `user_id` from JWT.
6. Receipt numbers are unique under concurrent submits; PDF uses the title **Donation Acknowledgment Receipt** and the non-verification disclaimer.
7. ADMIN can list/manage users (including activate/deactivate), list all payments, view summary report, and fully manage events.
8. CLIENT cannot access other users’ payments/receipts or mutate events.
9. Event dates validated; upcoming filter returns future published events.
10. APIs live under `/api/v1/` with pagination, consistent errors, and Swagger.
11. Layered architecture, Psycopg 3 pooling, parameterized SQL, env config, Docker Compose up, README complete.
12. Pytest covers Section 13 scenarios.

---

## 15. Open decisions (require your approval)

These do not expand scope; they freeze interpretation before Phase 2–3.

| # | Topic | Recommendation |
|---|--------|----------------|
| D1 | Can ADMIN submit donations via `POST /payments`? | **No.** CLIENT only. Admin views/reports. |
| D2 | `PUT /users/{id}` for CLIENT self-update? | **Admin only.** CLIENT uses a profile update on `PUT /auth/me` or we add no extra path and use a documented `PUT /users/{id}` self-check. Prefer **ADMIN-only users API** + `PATCH`/`PUT` on `/auth/me` for profile. Spec listed `PUT /users/{id}` without `/auth` profile update — **recommend adding `PUT /api/v1/auth/me` for self-update** (small, still auth module) OR allow CLIENT only when id matches. |
| D3 | Event types closed enum vs free text? | Closed enum (Section 7.6). |
| D4 | CLIENT visibility of `DRAFT` / `CANCELLED` / `COMPLETED`? | Hide `DRAFT`; show others. |
| D5 | Delete event HTTP status? | 204 No Content. |
| D6 | Receipt number format? | `NGR-YYYYMMDD-<random>` with unique constraint + retry; no extra table. |
| D7 | Display timezone for receipts? | Store UTC; display `Asia/Kolkata`. |
| D8 | JWT refresh tokens? | **Access token only** (e.g. 60 minutes) unless you require refresh. |
| D9 | Admin bootstrap? | On startup, if no ADMIN exists, create from `ADMIN_EMAIL` / `ADMIN_PASSWORD` env. |
| D10 | List events unauthenticated? | **No.** Authenticated only. |
| D11 | User delete API? | **No** (not in spec). Deactivate only. |
| D12 | Pagination metadata field names? | `items`, `page`, `page_size`, `total`. |

---

## 16. Implementation phases (unchanged)

| Phase | Output | Code? |
|-------|--------|-------|
| 1 | This PRD | No application code |
| 2 | Architecture, ER, SQL schema | Schema design only after approval |
| 3 | API contracts + authz matrix | Specs |
| 4 | Project skeleton + Cursor rules | Structure |
| 5 | FastAPI + Postgres + Psycopg pool | Config |
| 6 | Auth and users | Yes |
| 7 | Donations + PDF | Yes |
| 8 | Events | Yes |
| 9 | Tests, logging, errors | Yes |
| 10 | Docker + README | Yes |

**Stop after each phase for approval.**

---

## 17. Traceability to original brief

| Brief area | PRD coverage |
|------------|----------------|
| Two roles | Sections 3, 6 |
| Three tables | Section 7 |
| No ORM / Psycopg 3 / sync + pool | NFR-02, NFR-03 |
| No donation approval / no gateway | FR-PAY-14, FR-PAY-15, Section 9 |
| Receipt wording | Section 10 |
| API list `/api/v1` | Section 8 |
| Layered folders | Phase 4 (after approval); outlined in original request |
| Tests | Section 13 |
| Docker / docs | NFR-11, Phase 10 |

---

## 18. Risks and mitigations

| Risk | Mitigation |
|------|------------|
| Concurrent duplicate receipt numbers | Unique index + transactional retry |
| JWT with stale role/active flag | Load user from DB on each request |
| Clients enumerating others’ payment UUIDs | 404 on unauthorized access |
| Scope creep (extra tables, gateways, approval) | Reject unless explicitly approved |
| Admin lockout | Bootstrap env + deactivate rather than delete |

---

*End of Phase 1 PRD. No application code has been written. Awaiting approval and decisions D1–D12 before Phase 2.*
