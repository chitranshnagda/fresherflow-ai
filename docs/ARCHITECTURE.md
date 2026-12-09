# Architecture

Next.js serves the dashboard and proxies the versioned FastAPI API. FastAPI verifies Supabase access tokens and scopes user state to the verified subject. PostgreSQL stores jobs and workspaces. Alembic owns schema changes. Redis brokers Celery jobs and Beat schedules collection. The credential-free preview uses a separate SQLite database and a marked demo session.

Authorized provider adapters normalize postings before upserting stable source IDs. Ranking and money filters use explicit rules. Generated content uses a configured provider and stays separate from application submission.
