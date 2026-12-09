# Deployment

1. Configure `.env` with a unique database password and Supabase issuer and publishable key.
2. Configure the OAuth callback and allowlist the app origin in Supabase. Run `docker compose up --build`.
3. Verify the frontend and API health. Use the sample Caddyfile with your domain for TLS.
4. Set authorized job boards and optional Resend or AI credentials only in backend environment settings.
5. Run one Beat instance and one ingestion worker unless you have added distributed coordination for provider snapshots. Scale API replicas separately.
6. Set backups, alerts, infrastructure rate limits and certificate monitoring before exposing the app publicly.

Compose exposes Next.js on loopback and keeps PostgreSQL, Redis and the API on the container network. Add the dependencies in `backend/requirements-nlp.txt` and mount the model into both API and worker images for optional embeddings. Admin metrics show broker configuration and listing activity. A production deployment needs independent worker health monitoring.

## Vercel and Render handoff

The repository includes a Render Blueprint and Vercel Next.js configuration. The Blueprint declares paid starter instances. Review the plan and authorize any billing in Render before creating services. A connected Git repository is required.

1. Create or choose your Supabase project. Enable a supported asymmetric signing key, configure the email OTP template to include the token, and set Google OAuth and redirect URLs if you want Google sign-in.
2. Deploy the root `render.yaml`. Supply a migration-capable PostgreSQL `DATABASE_URL` on API and worker. The API runs migrations before deployment. Use environment groups or the service settings for the optional worker and API values documented in `.env.example`.
3. Import the same repository into Vercel using `frontend` as the root. Set `BACKEND_URL` to the HTTPS Render API origin, plus `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`. Keep all other keys on Render.
4. For Google AI Studio, set `AI_PROVIDER=gemini`, a model enabled for your project, and `AI_API_KEY` in Render. Configure Resend with a verified sender. See the integration guide for consent, webhook, and feed settings.
5. Validate OTP, OAuth, the API health route, a configured job refresh, one authorized delivery per channel, and one AI response before treating the deployment as live.

### FresherFlow project settings

Set `SUPABASE_URL` on the Render API and `NEXT_PUBLIC_SUPABASE_URL` on the Vercel frontend to `https://rsjklwukmyidhssjjapd.supabase.co`. Use the project's publishable key in Vercel. Keep the PostgreSQL connection string and provider secrets in Render's environment settings. Set `BACKEND_URL` in Vercel after Render assigns the API hostname. Add the final Vercel origin to the Supabase Auth redirect allowlist.
