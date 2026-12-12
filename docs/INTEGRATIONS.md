# Integrations

## Supabase

Use the project HTTPS URL for both backend and frontend. The frontend receives only the publishable key. Enable Google OAuth and TOTP enrollment and verification. Use asymmetric JWT signing. Set trusted `app_metadata.role` to `admin` for authorized operators and require a session with MFA.


## Job providers

Supply comma-separated authorized Greenhouse and Lever slugs. Collection uses board APIs and only stores official ATS-hosted links. Board entries that lose eligibility or disappear in a successful snapshot are marked inactive. Deduplication uses provider, board and posting ID. A separate employer or aggregator may post the same role under another identifier. Some sites provide update dates only. Original posting dates stay missing in those cases.

Authorized editors can import sourced government notices, walk-ins, placement drives and referrals from a JSON array using `python -m app.curation SOURCE PATH`. Set `CURATION_OFFICIAL_HOSTS` to approved official domains. Use the schema in `backend/app/curation.py` and include explicit eligibility, the original posting date, and a deadline where published. Loading a file records editor import time as verification. Verify each entry before import.

## Model and alerts

Set `AI_PROVIDER` to `openai`, `gemini` or `local`, and set `AI_MODEL` and provider credentials. Compatible local endpoints use `AI_LOCAL_BASE`. Optional semantic indexing requires a locally provisioned 384-dimensional model and the NLP dependencies. Model inputs can include resume text.

Set `RESEND_API_KEY` and a verified `ALERT_FROM`. Beat checks email settings every five minutes. Discovery runs every fifteen minutes, so instant delivery follows the next scheduled checks. Use a profile with matching signals to receive alerts.

## Chrome extension

Load `extension/` via Chrome's **Load unpacked** action. On a job page, analyze visible text or enter names and email to fill supported blank contact fields. The extension works with the current tab and does not request site-wide access or invoke submission.

## Additional job feeds

Adzuna, JSearch via RapidAPI, and Jooble are optional search feeds. Set the credentials in the worker, and set `AGGREGATOR_QUERY`, `AGGREGATOR_COUNTRY`, and `AGGREGATOR_OFFICIAL_HOSTS`. Only HTTPS links on explicitly approved employer or ATS hosts are indexed. JSearch must mark the application link direct. Adzuna or Jooble results containing only redirect or aggregator URLs are skipped. Lookup results are partial, so an omitted listing expires after 30 days without rediscovery instead of being deactivated on the next fetch. Use a provider plan that allows your intended storage, display, and redistribution.

## SMTP and messaging

SMTP is an alternative to Resend. Set `ALERT_FROM`, `SMTP_HOST`, optionally `SMTP_PORT`, and account credentials if required. Choose certificate-verified `starttls` (default) or `implicit` TLS.

Register the Telegram bot webhook at `/api/v1/webhooks/telegram` on the Render API with the same secret token that the API stores as `TELEGRAM_WEBHOOK_SECRET`. Set the bot username and token on both API and worker. The user must click **Start** in their private chat with the bot. Users can send `/stop` or disconnect in the workspace.

In Meta, use the Render API callback at `/api/v1/webhooks/whatsapp`, set the verification token, and subscribe to messages. Set the app secret so the API can verify payload signatures. Configure the sender phone ID, public sender number in international format without a plus sign, access token, and template. The approved template must have exactly two text body parameters in order: job and employer, then direct application URL. Users confirm by sending the single-use linking message and can later text `STOP`. Enable both channels only after testing with authorized recipients. Messaging is disabled in demo mode.

## Private PDF storage

Run `infrastructure/supabase-resumes.sql` in your Supabase project. It creates a private PDF-only bucket capped at 5 MB. Its policies scope each operation to the signed-in user's single résumé object. Downloads use 60-second signed links. Uploads are separate from the résumé text analyzer. Users can remove the object in Résumé Studio. Workspace deletion does not remove the separate Storage object or Supabase Auth identity.

### Register the FresherFlow Telegram webhook on Windows

After saving the Telegram variables in FastAPI Cloud and waiting for the deployment to reach Ready, open PowerShell. Paste the block below. Enter the BotFather token and the same webhook secret saved in FastAPI Cloud when prompted.

```powershell
$token = [pscredential]::new('bot', (Read-Host 'BotFather token' -AsSecureString)).GetNetworkCredential().Password
$secret = [pscredential]::new('webhook', (Read-Host 'Telegram webhook secret' -AsSecureString)).GetNetworkCredential().Password
try {
    $body = @{
        url = 'https://fresherflow-ai.fastapicloud.dev/api/v1/webhooks/telegram'
        secret_token = $secret
        allowed_updates = @('message')
    } | ConvertTo-Json -Compress
    $result = Invoke-RestMethod -Method Post -Uri "https://api.telegram.org/bot$token/setWebhook" -ContentType 'application/json' -Body $body -ErrorAction Stop
    if ($result.ok) { Write-Output 'Telegram webhook registered.' }
    else { Write-Output 'Telegram did not register the webhook.' }
} catch {
    Write-Output 'Webhook registration failed. Check the token and webhook secret in the hosting dashboard.'
} finally {
    Remove-Variable token, secret, body -ErrorAction SilentlyContinue
}
```

Open the FresherFlow alerts dialog, select **Telegram → Link account**, and open Telegram. If Telegram sends only `/start`, copy and send the complete linking command shown under Telegram in FresherFlow. A successful link produces a bot confirmation. Return to FresherFlow and click **Check connection**.

## Import jobs without a persistent worker

The **Import job listings** GitHub Actions workflow runs the existing feed importer once and writes to the application database. It does not run email or messaging alerts.

1. In the private repository, go to **Settings → Secrets and variables → Actions**. Add a repository secret named `JOB_SYNC_DATABASE_URL` with the app database connection string. Use a database role that can read and write the jobs table. Apply the database migrations before the first import.
2. Under **Variables**, set `GREENHOUSE_BOARDS` or `LEVER_BOARDS` to comma-separated employer board slugs you are authorized to use. For example, if the permitted URL is `https://job-boards.greenhouse.io/example`, enter `example` under `GREENHOUSE_BOARDS`. Search aggregators instead require the corresponding API secret and the approved query and hosts described above.
3. Open **Actions → Import job listings → Run workflow**, choose `main`, and run it. Reload the dashboard after the workflow succeeds. A run can succeed with zero results if the selected feeds have no eligible postings.
4. To opt into automatic imports every six hours, set the repository variable `FRESHERFLOW_SCHEDULED_IMPORTS` to `true`. Use either this schedule or Celery Beat to refresh boards for a given database.

The GitHub Actions import includes Jobicy by default, so the first run needs only the database secret. Jobicy allows redistribution of its public feed with attribution and links back to the original Jobicy posting. FresherFlow stores matching early-career roles from up to 20 cursor pages of each pass and honors the source expiry date when supplied. Set the repository variable `JOBICY_ENABLED` to `false` to exclude this source. For worker deployments, opt in with `JOBICY_ENABLED=true`. [Jobicy API terms and pagination](https://jobicy.com/jobs-rss-feed)

### India-focused jobs

- The Actions import defaults `JOBICY_GEO` to `india` to request remote roles open to applicants in India. Set it to `all` to import from every region. Cards retain the provider's eligibility label, such as APAC. This setting affects future imports and does not reclassify previously imported roles.
- For a broader set of India-based roles, subscribe to JSearch on RapidAPI and save the key as the GitHub Actions secret `JSEARCH_API_KEY`. Set `AGGREGATOR_COUNTRY=in` and set `AGGREGATOR_OFFICIAL_HOSTS` to the employer and ATS hosts approved for your feed, separated by commas. A provider result must include a direct approved application link.
- JSearch defaults to three India searches for fresher roles, graduate trainee positions, and internships if no shared query is set. To override this, set the variable `JSEARCH_QUERIES` to up to six searches, one per line. Each search requests one result page and can consume API quota. India stays in the saved location when the provider explicitly confirms the country.

For this repository's Actions importer, JSearch may fall back to a known third-party job board when no approved direct link is supplied. These cards are labeled **Third-party job board** and open the listing on that board. Set `JSEARCH_ALLOW_JOB_BOARDS=false` to restore direct-link-only imports.

### Production login

Enable Google under Authentication → Sign In / Providers and enable TOTP enrollment and verification under Authentication → Multi-Factor. Disable the Email sign-in provider and any other OAuth providers for this Google-only deployment. Users enroll an authenticator on their first Google login and verify its current code on subsequent logins. Email alerts are independent of sign-in.

Accounts created in Supabase Auth before 2026-12-11 09:53:13 UTC can enter with Google alone. Accounts created at or after that cutoff must complete TOTP verification. The backend checks the creation time in `auth.users` on each session request. The database role used by the backend needs SELECT access to `auth.users`. If the Auth schema cannot be read, login fails closed.

For FastAPI Cloud deployments without a Celery beat process, the GitHub Actions **Send Telegram job alerts** workflow checks subscriptions daily at 06:17 UTC. Configure the repository secret `TELEGRAM_BOT_TOKEN`, the repository secret `TELEGRAM_WEBHOOK_SECRET`, and the repository variable `TELEGRAM_BOT_USERNAME` with the same values as the API. It also uses the existing `JOB_SYNC_DATABASE_URL` secret. The workflow can be run manually after configuration. Subscribers need a linked Telegram chat and a profile with matching skills, location, or job interests. The first digest is due 24 hours after linking.
