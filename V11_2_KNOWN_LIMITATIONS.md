# v11.2 Known Limitations (2026-12-12)
- Private beta only: no HTTPS deployment, MFA, external pen test, signed
  Windows installer, license/trial, payments, website/legal — commercial
  readiness 43/100, not for sale/public launch.
- Ollama/Ember real generation NOT VERIFIED for v11.2 (VM has neither);
  owner-PC check pending. Benchmark quality pending validation-results.json.
- Studio image = PIL placeholder art (not diffusion); video = ffmpeg
  slideshow. Social publishing draft-only; SMTP/MCP need credentials/server;
  voice needs Chrome/Edge. Scheduler/workflows need external trigger.
- Share links are localhost-scoped until HTTPS deployment; now expire in
  30 days and are revocable.
- SQLite single-instance; most tables lack FK constraints (ownership in
  queries); DB not encrypted at rest.
- Research verifier is deterministic evidence matching, not semantic
  fact-checking; generic queries can still return insufficient evidence.
- Windows clean-machine install NOT VERIFIED; upgrade path is manual
  Expand-Archive over the existing folder (DB/.venv preserved).
