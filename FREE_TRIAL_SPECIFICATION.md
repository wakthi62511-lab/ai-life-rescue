# Free Trial Specification — AI LIFE RESCUE
Date: 2026-12-12 · Product version at writing: v10.1 (10.1.0) · Status: STRATEGY ONLY — no code, license enforcement, payment, account creation, or selling implemented in this phase. Final QA was running in parallel; re-verify counts/verdict after QA.
Labels: **[FACT]** verified from project files/live tests or cited source · **[ASSUMPTION]** untested belief · **[RECOMMENDATION]** proposal needing owner approval · **[UNKNOWN]** must verify before launch.

## Rules [RECOMMENDATION — not implemented]
30 full days, no card, no auto-payment/renewal, starts at license/account activation, remaining days shown in app (banner + Settings), reminders day 23/27/29 (in-app; email only if opted in), clear terms page, data preserved + exportable after expiry, never secretly charge.
## Experience
Full product during trial (no artificial crippling). Expiry = read/export mode: view/export own data, chat/research/agents paused until purchase; data never deleted by expiry. Grace: 3-day read-only grace messaging [RECOMMENDATION].
## Anti-abuse (privacy-light)
One trial per account email + device fingerprint hash (no excessive PII), server-side trial record (see LICENSE_SYSTEM_ARCHITECTURE.md), rate-limit activations, disposable-email soft flag (not hard block). Accept some abuse; do not DRM-punish honest users. Offline: signed trial token with expiry, periodic check when online, clock-tamper tolerance window.
## Metrics
Trial starts, activation→first-task, day-7 retention, trial→paid conversion [ASSUMPTION target 5–15%], expiry exports, support tickets/trial.

---
## v2 update — 2026-12-12 (v10.2, 252/252 QA reproduced)
Labels: [FACT] verified/cited · [ASSUMPTION] untested · [RECOMMENDATION] needs owner approval · [UNKNOWN] verify before launch. STRATEGY ONLY: no code, payment, license enforcement, trial restriction, account creation, publishing or selling in this phase.
### v2 specifics
Identity: email account + signed license token (server-issued); trial clock server-side, device fingerprint = hashed install ID only (privacy-light, disclosed). UI: days remaining banner at 30/14/7/3/1, expiry = read/export-only mode, data never deleted, upgrade voluntary, no card, no auto-charge, export (memory/tasks/files JSON+CSV) always available incl. after expiry. Anti-abuse: one trial per email+install hash, rate-limit activations, accept some abuse; never hardware-lock honest users. Offline: signed token with expiry + grace period, local features keep working in export mode. Terms page must state all of this before launch. NOT implemented yet [FACT].
