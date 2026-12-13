# Windows Installation Report — v10.3
[FACT] Owner PC runs the app (v10.1/v10.2 era, Python 3.13, Ollama llama3.2:3b+qwen3.5:4b). [UNKNOWN] Clean-machine Windows 11 install of v10.3 NOT tested in this VM — do not claim passed.
Current: setup-and-run.bat (self-locating, requirements recreate, port/health checks, Ollama guidance, DB backup, localhost only) + run.bat. Requires Python 3.11+ preinstalled — biggest friction.
[NOT IMPLEMENTED] Signed installer (.msi/.exe), bundled Python, first-run wizard UI, auto-update/rollback, uninstaller. Beta guide: PRIVATE_BETA_PLAN.md. Gate C FAIL until clean VM/PC test by a non-developer.
