# License System Architecture — AI LIFE RESCUE
Date: 2026-12-12 · Product version at writing: v10.1 (10.1.0) · Status: STRATEGY ONLY — no code, license enforcement, payment, account creation, or selling implemented in this phase. Final QA was running in parallel; re-verify counts/verdict after QA.
Labels: **[FACT]** verified from project files/live tests or cited source · **[ASSUMPTION]** untested belief · **[RECOMMENDATION]** proposal needing owner approval · **[UNKNOWN]** must verify before launch.

## Status: DESIGN ONLY — do not implement during QA.
## Components [RECOMMENDATION]
Account service (email+password/MFA optional, hosted small API+DB) · License service (generate/activate/validate/revoke, plan, seats/devices, trial start/end server-side) · Payment webhook receiver (MoR → license issue) · Customer portal (devices, recovery, invoices via MoR, export) · Support admin (lookup, reset activations, audit log).
## Validation design
Server is source of truth for trial/subscription (never client date alone). App receives signed license token (Ed25519, public key in app) with plan/expiry/device; validates offline; refreshes when online every ≤7 days; 14-day offline grace for paid, trial token expiry hard but data export always allowed. Device binding = hashed machine ID, user-manageable deactivation. License recovery via account email. Revocation list checked on refresh.
## Security/privacy
TLS, hashed passwords (argon2/bcrypt), rate limits, webhook signature verification, minimal PII, no chat/research content sent to license server, telemetry opt-in only, GDPR-style delete/export. Threats: token sharing, clock rollback, patched binary — mitigate, don't over-engineer; piracy loss < support/UX cost of harsh DRM [ASSUMPTION].
## Build order
Phase D/E after QA+Windows UAT: account+license API → trial → payment webhook → portal → in-app activation UI → expiry/export mode → abuse limits → pen-test license endpoints.

---
## v2 update — 2026-12-12 (v10.2, 252/252 QA reproduced)
Labels: [FACT] verified/cited · [ASSUMPTION] untested · [RECOMMENDATION] needs owner approval · [UNKNOWN] verify before launch. STRATEGY ONLY: no code, payment, license enforcement, trial restriction, account creation, publishing or selling in this phase.
### v2 architecture (documented, NOT implemented)
Components: account service (email+password/MFA later), license service (issue/activate/revoke, device seats), signed JWT-like token (Ed25519, server private key never in app), app verifies signature offline, periodic online refresh (e.g. 7–14 days) with grace, trial record server-side (client date never sole truth), payment webhooks (Paddle/Polar) → license state, recovery via email, support admin lookup. Privacy: store email, license, hashed install ID, activation timestamps — no content/memory leaves device. Security: webhook signature verify, idempotency, audit log, key rotation plan. Build only in Phase D/E after beta UAT + owner approval.
