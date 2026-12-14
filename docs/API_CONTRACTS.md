# API Contracts and Authorization Matrix — Phase 3

**Product:** NGO Donation & Event Management System  
**Status:** Draft — pending approval  
**Prerequisite:** PRD v1.0 and Phase 2 architecture, with decisions D1–D12 frozen.  
**Code:** None. This document is the contract implementers and tests follow.

Base URL: `/api/v1`  
OpenAPI: FastAPI Swagger at `/docs` and ReDoc at `/redoc` (framework defaults).

---

## 1. Conventions

### 1.1 Authentication

Protected routes require:

```http
Authorization: Bearer <access_token>
```

JWT is an access token only (D8). Claims: `sub` (user UUID string), `exp`, `iat`. A `role` claim may be present and is **not** authoritative. Every protected request reloads the user from `users` and rejects missing or `is_active = false` accounts with 401.

### 1.2 Success bodies

JSON uses `Content-Type: application/json; charset=utf-8` except the receipt PDF.

- Timestamps are ISO 8601 with offset, stored and returned in UTC (example: `2026-12-14T08:30:00Z`).
- Money is a JSON **string** with exactly two decimal places (example: `"1500.00"`). Never a JSON float in responses.
- Request `amount` may be a JSON number or a decimal string. The server parses it as a decimal. More than two fractional digits is a validation error. Value must be `> 0` and fit `NUMERIC(12,2)` (max `9999999999.99`).
- `null` is used for absent optional fields. Empty string is not a substitute for null on optional text fields.
- UUIDs are canonical lowercase strings.
- `password_hash` never appears in any response.

### 1.3 Pagination (D12)

Query parameters on every list endpoint:

| Param | Type | Default | Rules |
|-------|------|---------|--------|
| `page` | int | `1` | Minimum 1 |
| `page_size` | int | `20` | Minimum 1, maximum 100 |

```json
{
  "items": [],
  "page": 1,
  "page_size": 20,
  "total": 0
}
```

A page past the last page returns `200` with `items: []` and the real `total`. Sort orders are fixed per endpoint (no client sort parameter in v1).

### 1.4 Date filters

`date_from` and `date_to` are inclusive bounds on the filtered timestamp, ISO 8601 with timezone. If both are set and `date_from > date_to`, respond **422** `VALIDATION_ERROR`.

### 1.5 Error envelope (all non-2xx JSON)

```json
{
  "error": {
    "code": "PAYMENT_NOT_FOUND",
    "message": "Payment not found.",
    "details": {}
  }
}
```

`details` is an object. For validation failures:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request validation failed.",
    "details": {
      "errors": [
        {
          "loc": ["body", "amount"],
          "msg": "Amount must be greater than zero."
        }
      ]
    }
  }
}
```

Unknown JSON fields are **rejected** (422). This blocks clients from sending `role` or `user_id` on bodies that do not declare those fields.

### 1.6 Shared status mapping

| Situation | HTTP | `code` |
|-----------|------|--------|
| Body / query validation | 422 | `VALIDATION_ERROR` |
| Missing or bad `Authorization` | 401 | `NOT_AUTHENTICATED` |
| Expired, malformed, or bad signature JWT | 401 | `INVALID_TOKEN` |
| User missing or inactive on a protected route | 401 | `NOT_AUTHENTICATED` |
| Wrong role | 403 | `FORBIDDEN` |
| Resource hidden from caller (including cross-user payments) | 404 | endpoint-specific `*_NOT_FOUND` |
| Duplicate email | 409 | `EMAIL_ALREADY_REGISTERED` |
| Unhandled server error | 500 | `INTERNAL_ERROR` |

Login and inactive-account login both use **401** `INVALID_CREDENTIALS` with message `Invalid email or password.` so the API does not reveal whether the account exists or is inactive.

Delete success is **204** with an empty body (D5, and the same for any future delete). v1 has only event delete.

---

## 2. Closed enumerations

Values are exact strings (case-sensitive), matching `docs/schema.sql` checks.

**`role`:** `ADMIN` | `CLIENT`

**`donation_type`:**

- `General Donation`
- `Food Distribution`
- `Education Support`
- `Medical Support`
- `Festival Donation`
- `Other`

**`payment_method`:**

- `Cash`
- `UPI`
- `Bank Transfer`
- `Cheque`
- `Other`

**`event` `status`:** `DRAFT` | `PUBLISHED` | `CANCELLED` | `COMPLETED`

**`event_type`:**

- `Community Program`
- `Fundraiser`
- `Volunteer Drive`
- `Awareness Campaign`
- `Festival`
- `Other`

---

## 3. Field rules

| Field | Rules |
|-------|--------|
| `full_name` | Trimmed, 1–150 characters, not blank |
| `email` | Trimmed, valid email, max 255, stored lowercase |
| `phone` | Trimmed, 7–20 characters, charset `[0-9+\-() ]`, at least 7 digits |
| `password` | 8–128 characters. No complexity rules beyond length in v1 |
| `amount` | Decimal `> 0`, at most 2 fraction digits, max `9999999999.99` |
| `transaction_reference` | Optional, trimmed, 1–150 if present |
| `remarks` | Optional, trimmed, 1–2000 if present |
| `title` | Trimmed, 1–200 |
| `description` | Trimmed, 1–10000 |
| `location` | Trimmed, 1–255 |
| `start_date`, `end_date` | Timezone-aware datetimes; `end_date >= start_date` |

Whitespace-only strings fail validation. Optional strings that trim to empty are treated as omitted (`null`).

---

## 4. Shared schemas

### 4.1 `User`

```json
{
  "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "full_name": "Asha Rao",
  "email": "asha@example.com",
  "phone": "+919876543210",
  "role": "CLIENT",
  "is_active": true,
  "created_at": "2026-12-14T08:00:00Z",
  "updated_at": "2026-12-14T08:00:00Z"
}
```

### 4.2 `Payment`

```json
{
  "id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
  "receipt_number": "NGR-20261214-a1b2c3d4e5f6",
  "user_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "amount": "500.00",
  "donation_type": "Education Support",
  "payment_method": "UPI",
  "transaction_reference": "UPI12345",
  "remarks": null,
  "created_at": "2026-12-14T09:15:00Z"
}
```

`receipt_number` format: `NGR-` + UTC `YYYYMMDD` + `-` + 12 lowercase hex characters (D6).

### 4.3 `Event`

```json
{
  "id": "1b4e28ba-2fa1-11d2-883f-0016d3cca427",
  "title": "Winter food drive",
  "description": "Community meal distribution.",
  "event_type": "Community Program",
  "location": "Community Hall, Pune",
  "start_date": "2026-12-20T04:30:00Z",
  "end_date": "2026-12-20T09:30:00Z",
  "status": "PUBLISHED",
  "created_by": "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee",
  "created_at": "2026-12-14T08:00:00Z",
  "updated_at": "2026-12-14T08:00:00Z"
}
```

---

## 5. Authorization matrix

Legend: **Yes** = allowed. **401** = no valid active user. **403** = authenticated but wrong role. **404** = resource treated as absent (no existence leak). **—** = route does not apply.

Object rules override the route role when both apply.

| Method and path | No token | CLIENT | ADMIN |
|-----------------|----------|--------|-------|
| `POST /auth/register` | Yes | Yes (creates another CLIENT) | Yes (creates a CLIENT, not an admin) |
| `POST /auth/login` | Yes | Yes | Yes |
| `GET /auth/me` | 401 | Own profile | Own profile |
| `PUT /auth/me` | 401 | Own profile | Own profile |
| `POST /auth/change-password` | 401 | Own password | Own password |
| `GET /users` | 401 | 403 | Yes |
| `GET /users/{id}` | 401 | 403 | Yes, or 404 if id missing |
| `PUT /users/{id}` | 401 | 403 | Yes, or 404 if id missing |
| `PATCH /users/{id}/status` | 401 | 403 | Yes, or 404 if id missing |
| `POST /payments` | 401 | Yes | 403 |
| `GET /payments` | 401 | 403 | Yes |
| `GET /payments/my` | 401 | Own rows only | 403 |
| `GET /payments/reports/summary` | 401 | 403 | Yes |
| `GET /payments/{id}` | 401 | Own row; other ids **404** | Any, or 404 if missing |
| `GET /payments/{id}/receipt` | 401 | Own row; other ids **404** | Any, or 404 if missing |
| `POST /events` | 401 | 403 | Yes |
| `GET /events` | 401 | Non-draft only | All statuses |
| `GET /events/upcoming` | 401 | Published and future | Published and future |
| `GET /events/{id}` | 401 | Non-draft, else **404** | Any, or 404 if missing |
| `PUT /events/{id}` | 401 | 403 | Yes, or 404 if missing |
| `DELETE /events/{id}` | 401 | 403 | 204, or 404 if missing |

**Hard rules (not overridable by request fields):**

1. `POST /auth/register` always inserts `role = CLIENT`. There is no `role` field.
2. No endpoint changes `role`. Admin accounts come only from startup bootstrap (D9).
3. `POST /payments` sets `user_id` from the JWT. There is no `user_id` field on the body (D1).
4. `POST /events` sets `created_by` from the JWT. There is no `created_by` field on the body.
5. Deactivate does not delete the user or related payments (D11). Events that user created stay.
6. An admin cannot deactivate the **last** active `ADMIN`. That returns **409** `LAST_ADMIN`.
7. An admin can deactivate their own account. The next request with that token returns 401. Bootstrap does not run again if any `ADMIN` row still exists, including inactive ones. Operators recover via database or by keeping a second admin.

---

## 6. Auth

### 6.1 `POST /auth/register`

Public. Creates a CLIENT.

**Request**

```json
{
  "full_name": "Asha Rao",
  "email": "Asha@Example.com",
  "phone": "+919876543210",
  "password": "correct-horse"
}
```

**201** `User` with `role` `CLIENT`, `is_active` true, email stored as `asha@example.com`. No token.

| Failure | HTTP | Code |
|---------|------|------|
| Invalid fields | 422 | `VALIDATION_ERROR` |
| Email already registered (case-insensitive) | 409 | `EMAIL_ALREADY_REGISTERED` |

### 6.2 `POST /auth/login`

Public.

**Request**

```json
{
  "email": "asha@example.com",
  "password": "correct-horse"
}
```

**200**

```json
{
  "access_token": "<jwt>",
  "token_type": "bearer",
  "expires_in": 3600
}
```

`expires_in` is seconds (`JWT_EXPIRE_MINUTES * 60`). Email match is case-insensitive.

**401** `INVALID_CREDENTIALS` when the email is unknown, the password does not match, or `is_active` is false. Same message in all three cases.

### 6.3 `GET /auth/me`

Any active authenticated user.

**200** `User` for the token subject.

### 6.4 `PUT /auth/me`

Any active authenticated user. Replaces profile fields. Does not change `role`, `is_active`, or password (D2).

**Request**

```json
{
  "full_name": "Asha R. Rao",
  "email": "asha.rao@example.com",
  "phone": "+919876543210"
}
```

All three fields are required.

**200** updated `User`.

| Failure | HTTP | Code |
|---------|------|------|
| Invalid fields | 422 | `VALIDATION_ERROR` |
| Email taken by another user | 409 | `EMAIL_ALREADY_REGISTERED` |

Keeping the same email is success.

### 6.5 `POST /auth/change-password`

**Request**

```json
{
  "current_password": "correct-horse",
  "new_password": "new-correct-horse"
}
```

**200**

```json
{
  "message": "Password updated."
}
```

| Failure | HTTP | Code |
|---------|------|------|
| `new_password` fails length rules | 422 | `VALIDATION_ERROR` |
| `current_password` does not match | 400 | `CURRENT_PASSWORD_INVALID` |
| `new_password` equals `current_password` | 422 | `VALIDATION_ERROR` |

Existing JWTs stay valid until expiry. v1 does not revoke tokens.

---

## 7. Users (ADMIN only)

CLIENT on any route in this section: **403** `FORBIDDEN`.

### 7.1 `GET /users`

**Query**

| Param | Rules |
|-------|--------|
| `page`, `page_size` | Section 1.3 |
| `role` | Optional `ADMIN` or `CLIENT` |
| `is_active` | Optional boolean |
| `q` | Optional, trim, max 100. Case-insensitive substring on `full_name` or `email` |

**200** page of `User`. Order: `created_at DESC`, then `id ASC`.

### 7.2 `GET /users/{id}`

**200** `User`.  
**404** `USER_NOT_FOUND` if the UUID does not exist.  
**422** if `{id}` is not a UUID.

### 7.3 `PUT /users/{id}`

Same body as `PUT /auth/me`. Does not change `role`, `is_active`, or password.

**200** updated `User`.  
**404** `USER_NOT_FOUND`.  
**409** `EMAIL_ALREADY_REGISTERED`.

### 7.4 `PATCH /users/{id}/status`

**Request**

```json
{
  "is_active": false
}
```

`is_active` is required.

**200** updated `User`.  
**404** `USER_NOT_FOUND`.  
**409** `LAST_ADMIN` when the change would leave zero active admins. Message: `Cannot deactivate the last active admin.`

Setting `is_active` to its current value is success (no-op update, `updated_at` may change via the database trigger).

---

## 8. Payments

Static paths `/payments/my` and `/payments/reports/summary` are registered before `/payments/{id}`.

### 8.1 `POST /payments`

**CLIENT only** (D1). ADMIN receives **403**.

**Request**

```json
{
  "amount": "500.00",
  "donation_type": "Education Support",
  "payment_method": "UPI",
  "transaction_reference": "UPI12345",
  "remarks": "School kits"
}
```

`transaction_reference` and `remarks` may be omitted or null.

**201** `Payment`. `user_id` is the caller. `receipt_number` is generated inside the insert transaction. On unique collision, retry up to 5 times, then **500** `INTERNAL_ERROR`.

There is no status field and no approval step.

### 8.2 `GET /payments/my`

**CLIENT only.** ADMIN receives **403** and uses `GET /payments`.

**Query:** `page`, `page_size`, optional `donation_type`, `payment_method`, `date_from`, `date_to`.

`date_from` / `date_to` filter `created_at`. Results are always `user_id = current user`. A `user_id` query parameter is **rejected** (422) so it cannot widen scope.

**200** page of `Payment`. Order: `created_at DESC`, then `id ASC`.

### 8.3 `GET /payments`

**ADMIN only.**

**Query:** same as `/payments/my`, plus optional `user_id` (UUID).

**200** page of `Payment` for all donors matching filters. Same order.

### 8.4 `GET /payments/reports/summary`

**ADMIN only.** Not paginated.

**Query:** optional `donation_type`, `payment_method`, `date_from`, `date_to`, `user_id`. Same semantics as the admin list. Omitted filters mean “all rows”.

**200**

```json
{
  "total_count": 2,
  "total_amount": "750.50",
  "by_donation_type": [
    {
      "donation_type": "Education Support",
      "count": 1,
      "amount": "500.00"
    }
  ],
  "by_payment_method": [
    {
      "payment_method": "UPI",
      "count": 1,
      "amount": "500.00"
    }
  ]
}
```

- `total_amount` and group `amount` are decimal strings.
- Groups with `count = 0` are omitted.
- `by_donation_type` and `by_payment_method` are ordered by `amount` descending, then name ascending.
- Empty match: `total_count` 0, `total_amount` `"0.00"`, both arrays `[]`.

### 8.5 `GET /payments/{id}`

**200** `Payment` when the caller is ADMIN, or CLIENT and `payment.user_id` is the caller.

**404** `PAYMENT_NOT_FOUND` when the id does not exist **or** the caller is a CLIENT who does not own it.

### 8.6 `GET /payments/{id}/receipt`

Same authorization as `GET /payments/{id}` (**404** `PAYMENT_NOT_FOUND` for missing or not owned).

**200**

- `Content-Type: application/pdf`
- `Content-Disposition: attachment; filename="NGR-20261214-a1b2c3d4e5f6.pdf"` (the stored receipt number)

PDF content (required visible text):

| Item | Source |
|------|--------|
| NGO name | `NGO_NAME` config |
| Title | `Donation Acknowledgment Receipt` |
| Receipt number | `payments.receipt_number` |
| Donor full name, email, phone | joined `users` row |
| Amount | two decimal places |
| Donation category | `donation_type` |
| Payment method | `payment_method` |
| Transaction reference | value, or `—` if null |
| Donation date | `created_at` converted to `Asia/Kolkata` (D7), with the timezone name or offset visible |
| Acknowledgment | The statement below, verbatim |
| Generated at | current UTC time, also shown in Asia/Kolkata |

Acknowledgment statement (verbatim):

> This Donation Acknowledgment Receipt confirms that the NGO has recorded the donor’s declared contribution in its records. It is not proof of independent verification by a bank, UPI provider, or payment gateway.

The PDF is rendered per request. It is not stored.

---

## 9. Events

`GET /events/upcoming` is registered before `GET /events/{id}`.

### 9.1 `POST /events`

**ADMIN only.**

**Request**

```json
{
  "title": "Winter food drive",
  "description": "Community meal distribution.",
  "event_type": "Community Program",
  "location": "Community Hall, Pune",
  "start_date": "2026-12-20T10:00:00+05:30",
  "end_date": "2026-12-20T15:00:00+05:30",
  "status": "DRAFT"
}
```

`status` is required and may be any of the four values (an admin may publish on create).

**201** `Event`. `created_by` is the caller. Dates are stored and returned in UTC.

**422** `VALIDATION_ERROR` when `end_date < start_date` or an enum is invalid. Message for the date rule: `end_date must be greater than or equal to start_date.`

### 9.2 `GET /events`

Authenticated.

**Query:** `page`, `page_size`, optional `status`, `event_type`, `date_from`, `date_to`.

Date filters apply to `start_date` (inclusive).

**ADMIN:** all statuses. If `status` is omitted, no status filter.

**CLIENT:**

- If `status` is omitted, restrict to `PUBLISHED`, `CANCELLED`, `COMPLETED`.
- If `status` is one of those three, filter to that value.
- If `status` is `DRAFT`, **403** `FORBIDDEN`.

Past events are this list, not a separate path. A client sees past published or completed events by passing `date_to` earlier than now and, when they want finished programs only, `status=COMPLETED` or by reading `end_date` on returned rows. The server does not add an implicit “past” status set unless the client sends `status`.

**200** page of `Event`. Order: `start_date ASC`, then `id ASC`.

### 9.3 `GET /events/upcoming`

Any active authenticated user (CLIENT or ADMIN). Same result for both roles.

Definition: `status = PUBLISHED` AND `start_date > now()` (database UTC now).

**Query:** `page`, `page_size`, optional `event_type`. A `status` query parameter is rejected (422) because the status is fixed.

**200** page of `Event`. Order: `start_date ASC`, then `id ASC`.

### 9.4 `GET /events/{id}`

**ADMIN:** **200** any status, **404** `EVENT_NOT_FOUND` if missing.

**CLIENT:** **200** when status is `PUBLISHED`, `CANCELLED`, or `COMPLETED`. **404** `EVENT_NOT_FOUND` when missing or `DRAFT`.

### 9.5 `PUT /events/{id}`

**ADMIN only.**

**Request:** same fields as create, all required. This is a full replacement of editable columns. `created_by` and `created_at` stay unchanged. `updated_at` is set by the database trigger.

Any status may be written over any other status (`DRAFT`, `PUBLISHED`, `CANCELLED`, `COMPLETED`). No transition table in v1.

**200** `Event`.  
**404** `EVENT_NOT_FOUND`.  
**422** on invalid dates or enums.

### 9.6 `DELETE /events/{id}`

**ADMIN only.**

**204** empty body. Hard delete.  
**404** `EVENT_NOT_FOUND`.  
Payments are unaffected (no foreign key from payments to events).

---

## 10. Error code catalog

| Code | HTTP | When |
|------|------|------|
| `VALIDATION_ERROR` | 422 | Pydantic or cross-field rules |
| `NOT_AUTHENTICATED` | 401 | Missing bearer, unknown user, inactive user on protected routes |
| `INVALID_TOKEN` | 401 | Malformed, expired, or bad signature |
| `INVALID_CREDENTIALS` | 401 | Login failure, including inactive |
| `CURRENT_PASSWORD_INVALID` | 400 | Change-password current password mismatch |
| `FORBIDDEN` | 403 | Wrong role, or CLIENT asks for `DRAFT` events |
| `EMAIL_ALREADY_REGISTERED` | 409 | Register or email update conflict |
| `LAST_ADMIN` | 409 | Deactivating the last active admin |
| `USER_NOT_FOUND` | 404 | Admin user routes |
| `PAYMENT_NOT_FOUND` | 404 | Missing or not visible payment / receipt |
| `EVENT_NOT_FOUND` | 404 | Missing or draft hidden from CLIENT |
| `INTERNAL_ERROR` | 500 | Unexpected failure, including receipt-number retry exhaustion |

500 responses use message `An unexpected error occurred.` Details stay in logs, not in `details`.

---

## 11. Route index

| Method | Path | Auth |
|--------|------|------|
| POST | `/api/v1/auth/register` | Public |
| POST | `/api/v1/auth/login` | Public |
| GET | `/api/v1/auth/me` | User |
| PUT | `/api/v1/auth/me` | User |
| POST | `/api/v1/auth/change-password` | User |
| GET | `/api/v1/users` | ADMIN |
| GET | `/api/v1/users/{id}` | ADMIN |
| PUT | `/api/v1/users/{id}` | ADMIN |
| PATCH | `/api/v1/users/{id}/status` | ADMIN |
| POST | `/api/v1/payments` | CLIENT |
| GET | `/api/v1/payments` | ADMIN |
| GET | `/api/v1/payments/my` | CLIENT |
| GET | `/api/v1/payments/reports/summary` | ADMIN |
| GET | `/api/v1/payments/{id}` | Owner or ADMIN |
| GET | `/api/v1/payments/{id}/receipt` | Owner or ADMIN |
| POST | `/api/v1/events` | ADMIN |
| GET | `/api/v1/events` | User (visibility differs) |
| GET | `/api/v1/events/upcoming` | User |
| GET | `/api/v1/events/{id}` | User (visibility differs) |
| PUT | `/api/v1/events/{id}` | ADMIN |
| DELETE | `/api/v1/events/{id}` | ADMIN |

21 operations. No other business routes in v1.

---

## 12. Contract choices that go beyond a one-line PRD note

These freeze behavior the PRD left to Phase 3. They do not add tables, roles, or workflows.

| Topic | Contract |
|-------|----------|
| Self profile | `PUT /auth/me` (D2). Users API stays admin-only. |
| Money JSON | Response amounts are two-decimal strings. |
| Email | Stored and compared lowercase. |
| Password | 8–128 characters. |
| Remarks cap | 2000 characters at the API; column stays `TEXT`. |
| Cross-user payments | 404, not 403. |
| Draft events for CLIENT | 404 on detail; 403 if list filter asks for `DRAFT`. |
| Upcoming | Both roles; published and `start_date > now()` only. |
| Event list dates | Filter `start_date`, not `end_date`. |
| Summary report | Counts and sums overall, by category, and by method. |
| Last admin | Cannot deactivate the last active admin (409). |
| Register response | User object, no JWT. Client calls login next. |
| Extra JSON fields | Rejected, so `role` and `user_id` cannot be smuggled in. |

---

*End of Phase 3. No application code. Awaiting approval before Phase 4 (project skeleton and Cursor rules).*
