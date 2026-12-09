# Deployment

1. Configure `.env` with a unique database password and Supabase issuer and publishable key.
2. Configure the OAuth callback and allowlist the app origin in Supabase. Run `docker compose up --build`.
3. Verify the frontend and API health. Use the sample Caddyfile with your domain for TLS.
4. Set authorized job boards and optional Resend or AI credentials only in backend environment settings.
5. Run one Beat instance and one ingestion worker unless you have added distributed coordination for provider snapshots. Scale API replicas separately.
6. Set backups, alerts, infrastructure rate limits and certificate monitoring before exposing the app publicly.

Compose exposes Next.js on loopback and keeps PostgreSQL, Redis and the API on the container network. Add the dependencies in `backend/requirements-nlp.txt` and mount the model into both API and worker images for optional embeddings. Admin metrics show broker configuration and listing activity. A production deployment needs independent worker health monitoring.
