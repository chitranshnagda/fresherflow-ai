# API

The FastAPI OpenAPI schema is available at the backend's `/openapi.json`. Next.js proxies `/api/v1` from the same origin. Protected routes accept a bearer access token.

| Method and path under /api/v1 | Result |
|---|---|
| GET /health | Database liveness and demo mode |
| GET /jobs | Active postings filtered by title, location, type, work arrangement, category and match |
| GET /jobs/{id} | Listing details, provenance and match explanation |
| GET /workspace | Workspace state and revision |
| PUT /workspace | Replace validated state using an If-Match revision |
| DELETE /workspace | Delete application data and its alerts and audit association |
| GET, PUT /alerts | Read or set sign-in email delivery cadence |
| GET /insights | Current skill occurrences and sourced INR compensation |
| POST /resume/analyze | Extract recognized skill phrases and text headings |
| POST /semantic-search | Rank jobs using configured local embeddings and pgvector |
| POST /ai | Request model generation for a supported career task |
| POST /link-risk | Analyze supplied URL structure without fetching it |
| GET /admin/status | MFA-gated aggregate operational metrics |

Missing configuration yields explicit unavailable responses for model generation, email opt-in and semantic search.
