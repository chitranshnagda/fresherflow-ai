# Integrations

## Supabase

Use the project HTTPS URL for both backend and frontend. The frontend receives only the publishable key. Enable Google OAuth and email confirmation, set verification-code expiration and resend rate limits, and render `{{ .Token }}` in the email template. Use asymmetric JWT signing. Set trusted `app_metadata.role` to `admin` for authorized operators and require a session with MFA.

## Job providers

Supply comma-separated authorized Greenhouse and Lever slugs. Collection uses board APIs and only stores official ATS-hosted links. Board entries that lose eligibility or disappear in a successful snapshot are marked inactive. Deduplication uses provider, board and posting ID. A separate employer or aggregator may post the same role under another identifier. Some sites provide update dates only. Original posting dates stay missing in those cases.

Authorized editors can import sourced government notices, walk-ins, placement drives and referrals from a JSON array using `python -m app.curation SOURCE PATH`. Set `CURATION_OFFICIAL_HOSTS` to approved official domains. Use the schema in `backend/app/curation.py` and include explicit eligibility, the original posting date, and a deadline where published. Loading a file records editor import time as verification. Verify each entry before import.

## Model and alerts

Set `AI_PROVIDER` to `openai`, `gemini` or `local`, and set `AI_MODEL` and provider credentials. Compatible local endpoints use `AI_LOCAL_BASE`. Optional semantic indexing requires a locally provisioned 384-dimensional model and the NLP dependencies. Model inputs can include resume text.

Set `RESEND_API_KEY` and a verified `ALERT_FROM`. Beat checks email settings every five minutes. Discovery runs every fifteen minutes, so instant delivery follows the next scheduled checks. Use a profile with matching signals to receive alerts.

## Chrome extension

Load `extension/` via Chrome's **Load unpacked** action. On a job page, analyze visible text or enter names and email to fill supported blank contact fields. The extension works with the current tab and does not request site-wide access or invoke submission.
