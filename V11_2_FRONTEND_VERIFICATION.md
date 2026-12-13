# v11.2 Frontend Verification (2026-12-12)
- Static inventory: 72 distinct `data-act` actions in frontend/app.js, all 72
  have handlers in the ACTIONS map (asserted in tests; 8 extra handlers are
  invoked from static HTML). No unwired buttons found.
- `node --check frontend/app.js` OK. Badge v11.2 in index.html (asserted).
- Chat flows (sidebar CRUD/search/rename/delete, edit/regenerate, share/revoke,
  uploads, markdown/code copy, model selector, memory clear) covered by
  v11/v11.1/v11.2 API-level tests.
- Share confirm dialog now states the 30-day expiry.
- NOT VERIFIED: real-browser console errors, mobile device layout, voice
  (Chrome/Edge dependent) — no browser tooling in this VM.
