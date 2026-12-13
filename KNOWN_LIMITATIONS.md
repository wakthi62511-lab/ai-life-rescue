# KNOWN LIMITATIONS — 2026-12-12

- Owner-PC app validation + 50-prompt benchmark PENDING (app was not running; rerun RUN-VALIDATION.bat).
- .bat/.ps1 logic statically tested in Linux VM; real Windows run is the true test.
- Test suite flakes: occasional sqlite/auth failures on some runs; full rerun passes (132/132).
- Studio image = labelled PIL placeholder art, NOT AI diffusion; video = slideshow MP4.
- Social publish = draft queue; email needs owner SMTP credentials; MCP needs real server.
- Voice needs Chrome/Edge Web Speech. Scheduler reminder-oriented. Crisis detection keyword-based,
  not diagnosis, never contacts services — call 999 in emergency.
- No HTTPS/MFA/external pen test; SQLite single-instance; public deployment NOT READY.
- llama3.2:3b is small: good chat/basic Bangla, weak coding/long reasoning. GPU on owner PC helps speed.
- Ember/cloud provider optional env-key only; free window/paid behaviour documented in provider docs.

## v10.2
HTTPS/MFA/pen-test pending; Studio placeholder; social/email/MCP credentials; voice Chrome/Edge; benchmark quality pending validation-results.json; Windows v10.2 check pending; deterministic verifier not semantic.
