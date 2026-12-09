# Security

- FastAPI validates Supabase ES256 or RS256 using the issuer's JWKS. Configure asymmetric signing, verified email, OTP expiration and provider rate limits. Use an environment-specific redirect allowlist.
- The API trusts the JWT subject for ownership and server-managed app metadata for authorization. Admin access additionally requires AAL2. Enroll MFA in the identity-provider flow before using the admin page.
- Next.js proxies same-origin requests. The API uses bearer headers and leaves CORS disabled by default. Browser security headers restrict framing and script origins. The static Next.js build currently permits inline bootstrap scripts.
- The preview is a single shared identity with a publicly retrievable development token on its own owner-only runtime. It must run on a separate database with external integrations disabled.
- Provider fetches use explicit endpoints and skip redirects. Curated links require operator-approved HTTPS hosts. Link risk analysis performs zero outbound requests. User-controlled model input goes only to configured endpoints.
- AI prompts have no tools and treat job and candidate data as untrusted. Review generated text before using it. Resume text is user-scoped and no file upload endpoint is exposed.
- Input lengths and optimistic revisions are enforced. API throttling is per process and should be coupled with gateway throttling in multi-replica deployments. Audit events track workspace and email preference changes.
- Workspace deletion removes the application's records. Deletion of the Supabase identity and regulated retention management remain deployment work.
