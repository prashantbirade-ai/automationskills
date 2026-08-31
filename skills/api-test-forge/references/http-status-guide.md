# HTTP Status Code Reference for API Testing

## Status Code → Test Case Mapping

| Status | Meaning | When to assert it |
|---|---|---|
| 200 | OK | GET success, PUT/PATCH success |
| 201 | Created | POST success creating a resource |
| 204 | No Content | DELETE success, PUT with no body returned |
| 400 | Bad Request | Missing/invalid field, wrong type, failed validation |
| 401 | Unauthorized | No token, expired token, malformed token |
| 403 | Forbidden | Valid auth, insufficient role/scope |
| 404 | Not Found | Resource ID doesn't exist |
| 405 | Method Not Allowed | Wrong HTTP method on endpoint |
| 409 | Conflict | Duplicate record creation (same email, order, etc.) |
| 410 | Gone | Soft-deleted resource |
| 422 | Unprocessable Entity | Syntactically valid but semantically wrong (e.g., end date before start date) |
| 429 | Too Many Requests | Rate limit exceeded |
| 500 | Internal Server Error | **Never acceptable** — means unhandled exception (injection risk) |
| 503 | Service Unavailable | Downstream dependency down |

---

## Method × Expected Status Matrix

| Method | Success | Created | No Body | Client Error | Auth Error |
|---|---|---|---|---|---|
| GET | 200 | — | — | 400, 404 | 401, 403 |
| POST | 200, 201 | 201 | — | 400, 409, 422 | 401, 403 |
| PUT | 200 | — | 204 | 400, 404, 422 | 401, 403 |
| PATCH | 200 | — | 204 | 400, 404, 422 | 401, 403 |
| DELETE | 200, 204 | — | 204 | 404 | 401, 403 |

---

## Common API Error Response Patterns

### REST JSON Error Body
```json
{
  "error": "VALIDATION_ERROR",
  "message": "customerId is required",
  "field": "customerId",
  "code": 400
}
```

### Validation Array Pattern
```json
{
  "errors": [
    { "field": "email", "message": "must be a valid email" },
    { "field": "phone", "message": "must be 10 digits" }
  ]
}
```

### What to assert in test:
- Status code (always)
- `error` or `message` field contains the field name that failed
- No stack trace leaked in response body (security)
- Response time < 2000ms for error responses
