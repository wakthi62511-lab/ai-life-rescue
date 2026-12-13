# WINDOWS SETUP GUIDE — updated 2026-12-12

1. Extract ai-life-rescue.zip fully (files are at zip root now — no nested folder needed).
2. Double-click **setup-and-run.bat** inside the extracted folder.
   - Works from any folder; recreates requirements.txt if missing; if app already
     running it just opens the browser; backs up DB before start; localhost only.
3. Browser opens http://127.0.0.1:8000 — first account becomes admin.
4. Validation: double-click **RUN-VALIDATION.bat** (quick, no benchmark).
   It checks Python/Ollama/llama3.2:3b/app, starts app if set up but stopped,
   then asks app username/password (not stored). Send validation-results.json back.
5. Benchmark (50 prompts, long): only after quick passes —
   `powershell -ExecutionPolicy Bypass -File .\validate-windows.ps1 -Benchmark`
   from inside the project folder, or ask Muse first.

Prereqs: Python 3.11+ (Add to PATH), Ollama from ollama.com/download, model llama3.2:3b.
Troubleshooting: read the paused window error — launchers now say exactly what is missing.
Never port-forward 8000/11434. Stop app with Ctrl+C in its window.
Windows execution status: owner PC pending rerun with new launchers (built/tested statically in Linux VM).
