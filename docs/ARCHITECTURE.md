# Architecture

Next.js serves the dashboard and proxies the versioned FastAPI API. FastAPI verifies Supabase access tokens and scopes user state to the verified subject. PostgreSQL stores jobs and workspaces. Alembic owns schema changes. Redis brokers Celery jobs and Beat schedules collection. The credential-free preview uses a separate SQLite database and a marked demo session.

Authorized provider adapters normalize postings before upserting stable source IDs. Ranking and money filters use explicit rules. Generated content uses a configured provider and stays separate from application submission.

```mermaid
flowchart LR
    U[Browser] --> N[Next.js UI and API proxy]
    U --> A[Supabase Auth]
    N --> F[FastAPI]
    F --> P[(PostgreSQL and pgvector)]
    F --> L[Configured model provider]
    B[Celery Beat] --> R[(Redis)]
    R --> W[Celery worker]
    W --> J[Authorized job boards]
    W --> P
    W --> E[Resend]
```

## Write and read paths

A workspace update carries the last observed revision. PostgreSQL and SQLAlchemy reject conflicting writes, and successful writes record an audit event in the same transaction. List reads join a verified user's preferences at the API boundary. Standalone document pages remain behind the same session rules where they need data.

Each board refresh fetches a complete response before opening its write transaction. Posting IDs remain stable across refreshes. Missing records deactivate only after a successful snapshot. Source dates remain nullable. Curated entries can expire automatically by UTC deadline. When local embedding is enabled, the refresh process indexes a bounded batch of new or changed listings.

Email digests consume a per-user UTC window and store its cursor after a successful send or an empty match set. Resend idempotency keys are derived from the user and digest window. The current Compose topology uses one Beat and one ingestion worker.
