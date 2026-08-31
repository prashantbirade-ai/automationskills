# Security Test Payloads for API Testing

## SQL Injection

Use in any string field (names, IDs, search queries, descriptions):

```
' OR 1=1 --
' OR '1'='1
admin'--
1; DROP TABLE users--
' UNION SELECT null,null,null--
```

**Assert:** Status 400 or 422. Status must NOT be 500 (means it reached the DB layer).

---

## XSS (Cross-Site Scripting)

Use in name, description, title, comment fields:

```
<script>alert('xss')</script>
<img src=x onerror=alert(1)>
javascript:alert(1)
"><svg onload=alert(1)>
```

**Assert:** Response body does not echo back the raw payload unescaped.

---

## IDOR (Insecure Direct Object Reference)

Pattern: Authenticate as User A, then request User B's resource using User B's ID.

```
GET /api/v1/users/USER_B_ID/orders     ← with User A's token
GET /api/v1/orders/ORDER_B_ID          ← with User A's token
```

**Assert:** 403 Forbidden (not 200 with User B's data).

---

## Mass Assignment

Send protected/internal fields in POST/PUT body:

```json
{
  "name": "Test User",
  "email": "test@example.com",
  "role": "admin",
  "isAdmin": true,
  "verified": true,
  "credits": 99999
}
```

**Assert:** Protected fields are ignored in response. Role/credits unchanged.

---

## Path Traversal

Use in file-related endpoints or ID params:

```
../../etc/passwd
../config/database.yml
%2e%2e%2f%2e%2e%2fetc%2fpasswd
```

**Assert:** 400 or 404. Never a file content response.

---

## Oversized Payload

```
// 10,000 character string
"a".repeat(10000)

// Deeply nested JSON
{ "a": { "b": { "c": { ... 100 levels deep ... } } } }

// Large array
{ "items": Array(10000).fill({ sku: "X", qty: 1 }) }
```

**Assert:** 400 or 413 (Payload Too Large). Must not cause 500 or timeout >5s.

---

## Auth Edge Cases

| Scenario | Token Value | Expected |
|---|---|---|
| No token | Header absent | 401 |
| Empty token | `Authorization: Bearer ` | 401 |
| Malformed token | `Authorization: Bearer abc123` | 401 |
| Expired token | Valid JWT with past `exp` | 401 |
| Wrong scheme | `Authorization: Basic abc` on Bearer endpoint | 401 |
| Token for other env | Prod token on staging | 401 |
