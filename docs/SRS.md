# Software requirements specification

- Users can create a Supabase session via email code or Google when the provider is configured. The API checks signature, expiration, issuer and audience before using the session subject.
- Each user can read and update their own preferences, saved roles, searches, application status, company block list and learning progress.
- A curated or provider record has a stable identifier, provenance, location, kind, eligibility, visible verification time and an approved application URL.
- A compatible profile score uses supplied skills, locations and employment preferences. INR filters require sourced amounts with the correct time period.
- An opt-in email digest is sent only when configured and when new postings meet the match rules.
- Admin metrics require an administrator claim and an AAL2 session. Job ingestion and external content are untrusted inputs.
