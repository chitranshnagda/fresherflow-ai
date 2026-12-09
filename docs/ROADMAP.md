# Release status

| Phase | Implemented in this release | Pending |
|---|---|---|
| 1. Foundation | Monorepo, database migrations, SQLite demo, PostgreSQL/pgvector, Compose | Production environment provisioning |
| 2. Web and sign-in | Dashboard, shadcn-style button, responsive sidebar, light/dark, profile, Supabase OTP and Google paths | Live identity-provider verification, full onboarding flow |
| 3. Job discovery | Job search, matching, location and employment filters, profile and pay preferences, Greenhouse and Lever adapters | Adzuna, JSearch and Jooble adapters, cross-provider deduplication |
| 4. Background discovery | Celery and Beat refresh, inactive detection, configurable Resend alerts | Live email verification, SMTP alternative, delivery monitoring |
| 5. Career tools | Text resume analysis and text/print export, deterministic skills and match explanations, configurable OpenAI/Gemini/local generation, optional semantic indexing | Document uploads and signed storage, model-backed live verification |
| 6. Interview and learning | Skill practice checklist, saved progress, AI text question and feedback workflows | Voice/video, recording privacy controls, isolated coding execution |
| 7. Recruitment | Authorized editor imports and filters for drives, walk-ins, government notices and referrals | Live authorized feeds, referral verification workflow |
| 8. Applications | Company blocking, direct official links, job-specific letter workflow, manual application status | Consent and approved submission-provider integration, final-year placement workflow |
| 9. Channels and languages | Chrome MV3 source, English interface and Hindi navigation/discovery headline | Telegram and WhatsApp channels, full Hindi localization, browser-extension live testing |
| 10. Insights and ops | Skill counts, sourced compensation aggregates and admin MFA gate | Historical trends, live monitoring and admin identity verification |
| 11. Release checks | Pytest, Vitest, Playwright, Compose, CI, audit records and user data export | Scale testing, distributed rate limiting, strict nonce CSP, provider account deletion, security and compliance review |
