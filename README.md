# FresherFlow AI

FresherFlow helps students and recent graduates discover early-career opportunities and manage their job search. Use one workspace to set preferences, save jobs and searches, track applications, and prepare for interviews.

[Open FresherFlow](https://fresherflow-ai-zarj.vercel.app) · [API health](https://fresherflow-ai.fastapicloud.dev/api/v1/health) · [API reference](https://fresherflow-ai.fastapicloud.dev/docs)

## Features

- **Job discovery.** Search and filter listings, review skill matches, and follow original application links. Live listings depend on the configured feeds.
- **Application workspace.** Save jobs and searches, track application stages, and record notes.
- **Career toolkit.** Analyze résumé text, export to PDF, track skill gaps, and practice interviews with guided prompts.
- **Preferences and alerts.** Set location and pay preferences, choose an email digest frequency, and link Telegram for matching-job alerts.

## Production status

| Component | Status |
| --- | --- |
| Frontend | Deployed on Vercel |
| API and database | FastAPI Cloud connects to Supabase PostgreSQL |
| Google sign-in | Configured through Supabase Auth |
| Telegram | Account linking and a test message were verified. GitHub Actions checks for matching-job digests daily at 06:17 UTC; a live job digest has not yet been observed. |
| WhatsApp | Integration code is available. Meta setup and live verification are pending. |
| Email delivery | Frequency preferences can be saved. Delivery requires a configured Resend or SMTP sender and the background services. |

## Run the local demo

From the repository root with Node.js 22+ and Python 3.12 on Linux, macOS, or WSL:

```sh
python3 -m venv backend/.venv
backend/.venv/bin/pip install -r backend/requirements.txt
npm --prefix frontend ci
./infrastructure/run-demo.sh
```

Open `http://127.0.0.1:3000`. The demo uses six labeled sample listings, SQLite, and a shared preview identity. Use practice data. Live providers, model generation, and outbound messages require a configured deployment.

## Run PostgreSQL and Redis locally

Copy `.env.example` to `.env`, set `POSTGRES_PASSWORD` and `DATABASE_URL` with matching credentials, and configure Supabase Auth if you want to sign in. Then run:

```sh
docker compose up --build
```

Compose applies Alembic migrations before starting the API and background services.

## Deploy and configure integrations

1. **Database.** Use Supabase PostgreSQL. Apply migrations with `alembic upgrade head` from `backend/`. For a fresh Supabase database, you can use the SQL Editor with the [bootstrap script](infrastructure/supabase-bootstrap.sql).
2. **API.** Deploy the `backend` directory on FastAPI Cloud with Python 3.12. Set `DATABASE_URL` and `SUPABASE_URL` in the host’s environment settings.
3. **Frontend.** Import the repo into Vercel with `frontend` as the root directory. Set `BACKEND_URL`, `NEXT_PUBLIC_SUPABASE_URL`, and `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`. Set the Vercel URL as the Supabase Auth Site URL and add it to Redirect URLs.
4. **Background jobs.** Configure authorized job feeds. Use the GitHub Actions workflow below for Telegram alerts. Other background tasks can run through a Celery worker and one Beat scheduler with Redis.

Keep database credentials, bot tokens, and provider secrets in your hosting environment settings.

## Telegram job alerts

1. Configure `JOB_SYNC_DATABASE_URL` and `TELEGRAM_BOT_TOKEN` as GitHub Actions repository secrets. Use the same bot token as the API. Keep these values out of the repository and chat.
2. In FresherFlow, link Telegram from the alerts settings and complete the bot's linking command.
3. The [Send Telegram job alerts](.github/workflows/telegram-alerts.yml) workflow checks linked accounts daily at **06:17 UTC**. It sends a digest when an account is due (at least 24 hours since linking or its last check) and new jobs match its profile. A successful check can send zero messages if nothing is due or matched.
4. To verify delivery, open **GitHub Actions → Send Telegram job alerts → Run workflow**, select **Send one Telegram connection test**, and run it. The test sends one message only when exactly one Telegram chat is linked. It does not advance the job-alert schedule.

The workflow logs counts for linked, due, matched, sent, and failed digests. The connection test was accepted by Telegram and received in the linked bot chat on December 12, 2026. For more setup detail, see [Provider and webhook setup](docs/INTEGRATIONS.md).

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Deployment](docs/DEPLOYMENT.md)
- [Provider and webhook setup](docs/INTEGRATIONS.md)
- [Testing](docs/TESTING.md)
- [Release status](docs/ROADMAP.md)
