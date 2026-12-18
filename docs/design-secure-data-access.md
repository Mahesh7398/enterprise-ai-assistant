# Design: constrained natural-language data access and REST contract
**Status:** implemented read-only prototype; not arbitrary natural-language-to-SQL.  
**Related components:** assistant/agents.py, companion lakehouse/api.py.

## 1. Context
Users need revenue answers without knowing SQL. Letting a model emit executable SQL could cause incorrect metrics, unauthorized reads, costly queries, or writes. Use typed, allowlisted intents instead. The request path is deterministic and has no LLM-generated SQL.

## 2. API and interaction
```mermaid
sequenceDiagram
    participant U as User
    participant S as Assistant
    participant A as Revenue API
    participant D as Read-only SQLite
    U->>S: Revenue APAC January 2025
    S->>S: Parse region APAC, month 2025-01
    S->>A: GET /revenue?region=APAC&month=2025-01
    A->>A: Validate query parameters
    A->>D: Fixed SELECT with bound values
    D-->>A: Aggregate rows
    A-->>S: Rows and integer totals
    S-->>U: Formatted USD and source
```
Supported filters: month (YYYY-MM, 2025 synthetic demo), region (APAC, EMEA, NA), product (Analytics, CRM, Support). Empty filters mean all rows. No arbitrary joins, comparisons, raw records, forecasting or quarter resolution. Common unsupported requests are rejected; regex matching is not a complete semantic parser. Any recognized filter is echoed in results. A no-match response is identified separately from an outage.

GET /revenue returns rows {month,region,product,revenue_cents,order_count}, total_revenue_cents, total_orders. GET /health exposes latest published processing counts. FastAPI validates region/product and month shape. Column names are fixed program constants; values use SQLite placeholders. DB opens mode=ro. Only aggregate table and metrics are present, so raw order records cannot be fetched by this API. API returns 422 for invalid parameters and 503 when the snapshot cannot be opened. An integrity or malformed schema failure can still cause 500; production should catch and report it.

## 3. Design decisions
- Typed filter mapping instead of SQL generation: narrow language surface, testable, no execution of model output.
- API-mediated data access instead of giving agent database credentials: a central contract, reusable by UI/MCP, service boundaries.
- Precomputed Gold instead of querying Bronze: consistent metric semantics and bounded serving workload.
- No dynamic joins, order by or identifiers from user input. Revenue formatting uses Decimal on cents.
- No external network endpoints; explicit localhost ports.
- No user auth in demo. Production must add authentication and authorization before relying on access controls.

Alternative: generated SQL with SQL AST allowlisting, read-only warehouse principal, row/column permissions, scan/time limits and query preview. Even this would require semantic validation for business metrics. Another option is a governed semantic layer where the model generates structured metric intents. Neither alternative is implemented.

## 4. Test matrix
| Case | Expected |
|---|---|
| Revenue APAC January 2025 | Filter region=APAC, month=2025-01 |
| Revenue NA APAC | Reject ambiguous multi-region request |
| Revenue last quarter | Explain unsupported relative date |
| Top customers by revenue | Reject unsupported dimension |
| Region injection-like HTTP param | 422 |
| Invalid month 2025-99 | 422 |
| Missing serving database | HTTP 503 |
| Revenue API outage | Assistant states unavailable, no invented amount |
| No matching aggregate rows | Explicit no rows message |
| Drop table revenue | Restricted route, no execution |

## 5. Deployment considerations
Use OAuth and service-to-service identity, API gateway, audit logs (redact user questions where needed), principal-aware filters, allowlists, rate limits, query timeout, health versus readiness checks, and versioned API contract. API returns at most bounded Gold export in local demo; add pagination or top-N approved endpoints for larger results. Add fuzz tests for parser and injection payloads, contract tests and load tests before production. Never treat local regex as security enforcement.

## 6. Verification and gaps
Unit and API tests verify several cases above; integration smoke test can use both localhost services. No real identity integration, no user/customer-level metrics, no SQL AST generation, no gRPC service, no live Azure or enterprise host integration. Report actual measured results only.
