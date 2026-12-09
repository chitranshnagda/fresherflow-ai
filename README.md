# FresherFlow AI

A job discovery and career workspace for students and recent graduates. FastAPI stores profiles, saved searches, tracked applications, and job data. Next.js serves the web dashboard. PostgreSQL, Redis, Celery and Beat run the provider ingestion and email alert pipeline.

## Run the demo

From the repository root with Node 22+ and Python 3.12:

```sh
python3 -m venv backend/.venv
backend/.venv/bin/pip install -r backend/requirements.txt
npm --prefix frontend ci
./infrastructure/run-demo.sh
```

Open http://127.0.0.1:3000. The demo has six labeled samples, a persistent SQLite workspace and one shared preview identity. Use practice data. The dashboard shows the same workflows that production sessions use. External delivery, official applications, and model generation are unavailable in the demo.

## Run with PostgreSQL and Redis

Copy `.env.example` to `.env`, set a PostgreSQL password and its URL-encoded value in `DATABASE_URL`, and configure the Supabase settings. Then run:

```sh
docker compose up --build
```

Compose runs migrations before starting the API and workers. Public deployment requires a TLS proxy, Supabase configuration, operational monitoring and access controls. See [deployment](docs/DEPLOYMENT.md), [integrations](docs/INTEGRATIONS.md) and [release status](docs/ROADMAP.md).
