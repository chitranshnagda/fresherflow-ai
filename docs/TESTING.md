# Testing

Run from the repository root:

```sh
PYTHONPATH=backend backend/.venv/bin/pytest tests
backend/.venv/bin/ruff check backend tests
npm --prefix frontend run typecheck
npm --prefix frontend test
(cd frontend && npx eslint . && npx playwright install chromium)
```

With a fresh demo server running, execute `npm --prefix frontend run e2e`. To use an installed browser, set `CHROMIUM_PATH`. The suite covers authenticated listing access, user isolation, revision conflicts, sample fixture integrity, provider URL checks, compensation rules, mobile navigation, and saved and tracked state across reloads.

On a clean PostgreSQL instance, run `alembic upgrade head` and `alembic check` from `backend/`. The CI workflow repeats lint, tests, type checking and the production frontend build. Provider credentials and mail delivery require separate live integration tests.

The workspace smoke check exercises the Redis broker and a Celery refresh with no external boards configured. Core browser tests use a production Next.js build against the local demo API. For a live acceptance run, verify authorized board fetches, JWT issuance and email delivery using the deployment's actual accounts.
