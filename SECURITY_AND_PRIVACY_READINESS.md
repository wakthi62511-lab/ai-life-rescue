# Security and Privacy Readiness — AI LIFE RESCUE
Date: 2026-12-12 · Checklist; [FACT] = in v10.2, [GAP] = before selling.
## Done [FACT]
Invite-only auth, per-user isolation, CSRF, SSRF-guarded fetch (pinned-IP/redirect validation), XSS escaping, secret scan clean, pip-audit clean (252/252 QA), backup/restore, untrusted web content isolation, env-only API keys (not in DB/memory), local SQLite data.
## Gaps before commercial launch [GAP]
Signed installer + checksum; auto-update with signature verify; MFA (web phase); HTTPS (web phase); pen test; privacy policy/terms/refund/DPA; data export completeness test; DB encryption at rest option; API-key storage via OS credential vault; crash/error reporting opt-in only; license-token security (see LICENSE_SYSTEM_ARCHITECTURE.md); third-party/model license audit + notices; search-provider commercial ToS verify; support access policy (never ask passwords/keys); vulnerability disclosure contact.
## Privacy promise to keep
Customer content/memory/files stay on device by default; only search queries/fetched URLs and (if chosen) cloud-model prompts leave device — disclose exactly this on website + in app.
