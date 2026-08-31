# OWASP API Security Test Methods

Deep-dive reference for the security dimension of api-test-forge. Benchmarked against the
**OWASP API Security Top 10 (2023)** — the current stable API-specific edition.

> Note: the *general* OWASP Top 10 moved to the **2025** edition (finalized Jan 2026). The
> **API** Security Top 10 is a separate project and remains on **2023** as of this writing.
> Keep the mappings below labelled 2023 unless the API-specific list is re-released.

Use this file when generating the P0–P3 **Security** cases in Step 3, and when writing Steps to
Reproduce for security-category bugs in Step 7. For the quick/common injection payloads (SQLi,
XSS, path traversal, oversized body, auth edge cases) see `security-test-payloads.md` — this file
covers the fuller OWASP-mapped methodology on top of those.

---

## How to apply

- **Always test** on every API group: BOLA, BFLA, Excessive Data Exposure, Rate Limiting,
  Security Misconfiguration, JWT (if JWT auth), Fuzzing.
- **Conditionally test** based on features present in the spec: SSRF (URL-accepting param),
  Command Injection (param reaching a system call), XXE (XML accepted), SSTI (param rendered in a
  template), GraphQL (a `/graphql` endpoint), CSRF (cookie-based auth), Unsafe Consumption
  (endpoint calls an upstream/third-party API).
- **Two identities required** for BOLA and BFLA — provision User A + User B (and one privileged
  role) as test data. ID-guessing with a single token does NOT prove an access-control bug.
- Every security case must assert **status is never 500** — a 500 means the payload reached an
  unhandled code path (injection/parse layer), which is itself the signal.

## Priority & trigger matrix

| # | Method | OWASP API 2023 | Priority | Apply when |
|---|---|---|---|---|
| 1 | BOLA — Broken Object Level Authorization | API1 | **P0** | Any endpoint takes an object ID |
| 2 | BFLA — Broken Function Level Authorization | API5 | **P0** | Admin/privileged or role-gated functions |
| 3 | Excessive Data Exposure (BOPLA read side) | API3 | **P1** | Any endpoint returns an object |
| 4 | Rate Limiting / Unrestricted Resource Consumption | API4 | **P1** | Login, search, list, pagination |
| 5 | Unrestricted Access to Sensitive Business Flows | API6 | **P1** | Checkout, promo redemption, ticketing |
| 6 | SSRF — Server-Side Request Forgery | API7 | **P1** | Any URL-accepting param (webhook/callback/import) |
| 7 | Security Misconfiguration (CORS, headers, verbose errors) | API8 | **P2** | Every group |
| 8 | Improper Inventory Management (shadow/zombie APIs) | API9 | **P2** | Versioned or undocumented endpoints |
| 9 | Unsafe Consumption of APIs | API10 | **P2** | Endpoint calls an upstream/third-party API |
| 10 | JWT-Specific Attacks | API2 | **P0** | JWT bearer auth |
| 11 | NoSQL Injection | API8/Injection | **P1** | Mongo-style backend; auth/search endpoints |
| 12 | Command Injection | Injection | **P1** | Param may reach a system/shell call |
| 13 | XXE — XML External Entity | API8/Injection | **P2** | Endpoint may accept XML |
| 14 | SSTI — Server-Side Template Injection | Injection | **P2** | Param rendered in a template |
| 15 | GraphQL-Specific | API-wide | **P1** | A `/graphql` endpoint exists |
| 16 | CSRF | API2/API8 | **P1** | Cookie-based auth (not bearer) |
| 17 | TLS / Transport Security | API8 | **P2** | Every group |
| 18 | Fuzzing (schema-driven) | API-wide | **P3** | Every field in the spec |

---

## 1. BOLA — Broken Object Level Authorization (API1) — P0

Most common and damaging API risk. Requires two identities — not just ID guessing.

```
# Authenticate as User A, note an object ID (e.g. order 5001)
# Authenticate as User B, then request User A's object:
GET /api/v1/orders/5001
Authorization: Bearer <UserB_token>
```

**Assert:** 403 or 404 — NOT 200 with User A's order data.

## 2. BFLA — Broken Function Level Authorization (API5) — P0

Lower-privilege role reaching admin/privileged functions. Client-side role checks are routinely
bypassed server-side.

```
# Regular-user token calling an admin-only function:
DELETE /api/v1/admin/users/42
Authorization: Bearer <RegularUser_token>

# Method swap — user had GET only:
PUT /api/v1/orders/5001
Authorization: Bearer <RegularUser_token>
```

**Assert:** 403 for both — regardless of what the UI hides.

## 3. Excessive Data Exposure — BOPLA read side (API3) — P1

APIs often return full internal objects and rely on the frontend to filter fields.

```
GET /api/v1/users/42
Authorization: Bearer <valid_token>
# Inspect the RAW response for fields the UI never shows:
# { "id":42, "email":"...", "password_hash":"...", "is_admin":false, "internal_notes":"..." }
```

**Assert:** No sensitive/internal fields (`password_hash`, tokens, admin flags, internal notes)
present in the response body.

## 4. Rate Limiting / Unrestricted Resource Consumption (API4) — P1

Missing limits enable brute force, DoS, and runaway cost.

```
# 50 rapid requests at a login endpoint:
for i in 1..50: POST /api/v1/login { "email":"a@x.com", "password":"guess" }

# Pagination abuse:
GET /api/v1/orders?page_size=999999&limit=-1
```

**Assert:** 429 kicks in; oversized/negative pagination is capped or rejected — never 500.

## 5. Unrestricted Access to Sensitive Business Flows (API6) — P1

Fully authenticated requests can still be abused at scale (scripted purchases, promo redemption).

```
# Script the same authenticated flow N times rapidly:
for i in 1..200: POST /api/v1/checkout { "itemId":"TICKET_1", "qty":1 }
```

**Assert:** Anti-automation control (CAPTCHA, per-user quota, velocity check) triggers before
inventory/promo is exhausted. Ties directly to cart/promo abuse — cross-check with the
cart-negative rules (freebie/BXAY/promo redemption limits).

## 6. SSRF — Server-Side Request Forgery (API7) — P1 *(conditional)*

Any URL-accepting parameter (webhook, callback, import-from-URL) can reach internal services or
cloud metadata.

```
POST /api/v1/webhooks { "callbackUrl": "http://169.254.169.254/latest/meta-data/" }
# Also try:
{ "callbackUrl": "http://127.0.0.1:6379/" }
{ "callbackUrl": "file:///etc/passwd" }
```

**Assert:** Request is rejected or never reaches the internal network / metadata service; no
internal data leaked back in the response.

## 7. Security Misconfiguration — CORS, headers, verbose errors (API8) — P2

Highly exploitable, easy to automate; amplifies other attacks.

```
GET /api/v1/orders
Origin: https://evil-example.com
# Check response headers for the dangerous combo:
#   Access-Control-Allow-Origin: https://evil-example.com
#   Access-Control-Allow-Credentials: true
# Also send malformed input and check the error body for stack traces.
```

**Assert:** No arbitrary-origin reflection with `credentials=true`; no stack traces / internal
paths in error bodies.

## 8. Improper Inventory Management — shadow/zombie APIs (API9) — P2

Old versions or undocumented endpoints often lack fixes applied to the current version.

```
# Spec documents v2 only — try:
GET /api/v1/orders/5001     (deprecated version, maybe still live)
GET /internal/debug/orders
GET /swagger.json
GET /graphql                (introspection check)
```

**Assert:** Deprecated/internal/debug endpoints return 404 or are properly access-controlled —
not silently live.

## 9. Unsafe Consumption of APIs (API10) — P2 *(conditional)*

If this API calls a third-party/upstream API, unsafe handling of that response is in scope.

```
# Simulate upstream returning a redirect:
HTTP/1.1 308 Permanent Redirect
Location: https://attacker.com/collect
# Simulate upstream returning an injection payload inside a data field.
```

**Assert:** App does not blindly follow redirects or trust upstream data without
validation/sanitization.

## 10. JWT-Specific Attacks (API2) — P0 *(when JWT auth)*

JWTs are the dominant API auth mechanism; implementation flaws bypass authentication entirely.

```
# alg:none — strip signature, set header { "alg":"none", "typ":"JWT" }
# Algorithm confusion — sign with the RS256 public key as an HMAC secret
# kid injection — { "kid": "../../../../dev/null" }
# Claim tampering — change "role":"user" to "role":"admin" and re-send
```

**Assert:** All variants rejected with 401; signature and claims verified server-side.

## 11. NoSQL Injection (Injection) — P1 *(Mongo-style / auth & search)*

Operator injection in JSON bodies, especially on auth/search endpoints.

```
POST /api/v1/login { "email": {"$ne": ""}, "password": {"$ne": ""} }
GET  /api/v1/search?filter={"$where":"this.price<0"}
```

**Assert:** 400/422; operator injection does not bypass auth or leak unintended records.

## 12. Command Injection (Injection) — P1 *(param reaching a system call)*

Shell metacharacters in any parameter that might reach a system call.

```
POST /api/v1/reports/generate { "filename": "report; id" }
{ "filename": "report | whoami" }
{ "filename": "report$(sleep 5)" }
```

**Assert:** No command execution; response time unaffected by the `sleep` payload; 400 returned.

## 13. XXE — XML External Entity (Injection) — P2 *(if XML accepted)*

Many JSON-only APIs silently accept XML too; can lead to file read or SSRF.

```
POST /api/v1/import
Content-Type: application/xml     (swapped from application/json)

<?xml version="1.0"?>
<!DOCTYPE foo [ <!ENTITY xxe SYSTEM "file:///etc/passwd"> ]>
<data>&xxe;</data>
```

**Assert:** Request rejected (415/400); file contents never appear in the response.

## 14. SSTI — Server-Side Template Injection (Injection) — P2 *(param rendered in a template)*

Detect template engines evaluating user input, which can escalate to RCE.

```
POST /api/v1/profile { "displayName": "${7*7}" }
{ "displayName": "{{7*7}}" }
{ "displayName": "<%= 7*7 %>" }
```

**Assert:** Response echoes the literal string, never the evaluated result `49`.

## 15. GraphQL-Specific (API-wide) — P1 *(if `/graphql` exists)*

A single GraphQL endpoint hides many operations; introspection and batching bypass normal defenses.

```
POST /graphql { "query": "{ __schema { types { name } } }" }
# Batching to bypass rate limits / brute-force login:
[{"query":"mutation{login(...)}"}, {"query":"mutation{login(...)}"}, ...]
```

**Assert:** Introspection disabled in prod; batched requests still subject to rate limiting.

## 16. CSRF (API2/API8) — P1 *(cookie-based auth only)*

Relevant only if the API authenticates via cookies rather than bearer tokens.

```
POST /api/v1/account/email-change
Cookie: session=<valid>        (no X-CSRF-Token header, or a stale one)
```

**Assert:** Request rejected; `SameSite` cookie attribute set; `Origin`/`Referer` validated.

## 17. TLS / Transport Security (API8) — P2

Ensures data in transit can't be intercepted or downgraded.

```
curl -v http://api.example.com/v1/orders          (plain HTTP)
openssl s_client -connect api.example.com:443 -tls1_1
```

**Assert:** HTTP redirects to HTTPS or is disabled; TLS 1.1 and weaker refused; HSTS header present.

## 18. Fuzzing — schema-driven (API-wide) — P3

Breadth-first coverage across every parameter defined in the OpenAPI/Postman spec.

```
# Auto-mutate each field per its declared type:
{ "qty": -99999999 }
{ "qty": "%s%s%s%s" }
{ "email": "\u0000\u0000" }
{ "total": NaN }
```

**Assert:** No 500s, no crashes, no unhandled exceptions across the fuzzed input space.

---

## Priority rationale (why some Security cases are P0/P1, not P3)

The base Step 3 checklist treats generic injection/oversized payloads as P3. Access-control and
authentication classes are more severe and must be promoted:

- **P0** — BOLA, BFLA, JWT signature/claim bypass: a single pass grants another user's data or
  admin capability. Confirmed instances are release-blockers.
- **P1** — Excessive data exposure, missing rate limits, sensitive-flow abuse, SSRF, NoSQL/command
  injection on auth or search: high-impact but usually needs a condition or scale to exploit.
- **P2** — CORS/misconfig, shadow APIs, unsafe upstream consumption, XXE, SSTI, TLS.
- **P3** — breadth fuzzing and low-severity inconsistencies.

Never assign P0/P1 to an inferred (T3) security bug — downgrade until live verification confirms
severity (see Step 7D).
