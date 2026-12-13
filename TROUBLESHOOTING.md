# Troubleshooting

- validate-windows.ps1 not found: you are in the wrong folder — use
  RUN-VALIDATION.bat inside the extracted folder, or cd to it first.
- requirements.txt missing: new setup-and-run.bat recreates it; or
  re-extract the full zip (partial extract is the usual cause).
- Bat opens and closes: run it from cmd inside the folder to see the error;
  check backend\main.py exists (fully extracted?).
- Port 8000 busy (WinError 10048): old app running — Ctrl+C its window.
- Site can't be reached: app window closed; restart uvicorn command.
- Failed to fetch: app stopped or wrong port; restart + Ctrl+F5.
- Model answers as Llama: old version running — update zip, restart,
  check version badge, ask Who are you? again.
- Bangla quality weak: llama3.2:3b limit; try qwen model in selector.
- Ollama offline: open Ollama app; check http://127.0.0.1:11434/api/tags.
