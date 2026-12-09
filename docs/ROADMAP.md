# Release status

| Phase | Implemented in this release | Pending |
|---|---|---|
| 1. Foundation | Monorepo, database migrations, SQLite demo, PostgreSQL/pgvector, Compose | Production environment provisioning |
| 2. Web and sign-in | Dashboard, shadcn-style button, responsive sidebar, light/dark, profile, Supabase OTP and Google paths | Live identity-provider verification, full onboarding flow |
| 3. Job discovery | Job search, matching, location and employment filters, profile and pay preferences, Greenhouse, Lever, Adzuna, JSearch and Jooble adapters, exact application-link deduplication | Live feed verification and cross-board matching when application URLs differ |
| 4. Background discovery | Celery and Beat refresh, inactive detection, configurable Resend and TLS SMTP alerts | Live email verification and delivery monitoring |
| 5. Career tools | Text resume analysis and text/print export, deterministic skills and match explanations, configurable OpenAI/Gemini/local generation, optional semantic indexing and private Supabase PDF storage with signed downloads | Live storage and model verification, uploaded-document text extraction |
| 6. Interview and learning | Skill practice checklist, saved progress, AI text question and feedback workflows, local spoken prompts and video self-preview | Recorded feedback and isolated coding execution |
| 7. Recruitment | Authorized editor imports and filters for drives, walk-ins, government notices and referrals | Live authorized feeds, referral verification workflow |
| 8. Applications | Company blocking, direct official links, job-specific letter workflow, manual application status and final-year placement-drive shortcut | Authorized provider submission with explicit consent |
| 9. Channels and languages | Chrome MV3 source, English interface and Hindi navigation/discovery headline, linked Telegram and WhatsApp digest workflows | Live messaging verification, full Hindi localization, browser-extension live testing |
| 10. Insights and ops | Skill counts, sourced compensation aggregates and admin MFA gate, weekly discovery history | Live monitoring and admin identity verification |
| 11. Release checks | Pytest, Vitest, Playwright, Compose, Render Blueprint, Vercel configuration, CI, audit records and user data export | Scale testing, distributed rate limiting, strict nonce CSP, provider account deletion, security and compliance review |
