# Windows Installer — AI LIFE RESCUE v12.0

Goal: a beginner installs and runs AI LIFE RESCUE **without PowerShell
knowledge**. Two routes exist today; a third is prepared but not yet built.

## Route A — ZIP one-click (works now, owner-verified pattern)

1. Extract `ai-life-rescue-FIXED-v12.0.zip` fully (right-click → Extract All).
2. Double-click **`setup-and-run.bat`** inside the extracted folder.
   It automatically: finds the project folder, recreates `requirements.txt`
   if missing, detects an already-running copy (opens the browser instead of
   erroring), detects port 8000 conflicts, checks Python **3.11+**, creates
   `.venv`, installs pinned dependencies, checks Ollama and **asks before**
   downloading the ~2 GB `llama3.2:3b` model, backs up an existing database,
   starts the app on `http://127.0.0.1:8000`, and opens the browser **only
   after the health check passes** (polls up to ~60s).
3. Create the first account (becomes admin), then follow the **First-run
   setup wizard** card on the Dashboard: it detects Ollama/models live and
   guides each missing step. It never downloads or runs anything for you.
4. Later launches: double-click **`run.bat`** (or `setup-and-run.bat` again —
   both are safe to re-run). Stop with Ctrl+C in the app window.

Requirements: Windows 10 1809+ / Windows 11, Python 3.11+ from
python.org with "Add python.exe to PATH", internet for first dependency
install, Ollama (free, ollama.com/download) + a model for real AI answers.
Without Ollama the app still runs with honest fallback replies (not real AI).

## Route B — Inno Setup installer (prepared, NOT built/signed yet)

`installer/ai-life-rescue.iss` is a complete Inno Setup 6 script:
per-user install to `%LOCALAPPDATA%\AI Life Rescue` (**no admin rights**),
desktop/start-menu shortcuts to the one-click launcher, Python-missing
warning during install, upgrade-safe (user data preserved), and an
uninstall data prompt that **defaults to keeping your data**.

Honest status:
- **Not compiled**: Inno Setup is Windows-only; this build VM is Linux.
  Compile on Windows with the free Inno Setup 6 (jrsoftware.org) — steps are
  in the script header. Output: `AI-Life-Rescue-Setup-v12.0.exe`.
- **Unsigned**: no code-signing certificate yet, so SmartScreen will warn
  ("Windows protected your PC" → More info → Run anyway). Never describe
  the installer as signed until SignTool is configured in the script.
- **Not clean-machine tested**: first beta tester install is the real test.

## Uninstall

- ZIP route: double-click **`uninstall.bat`**. It asks you to type
  `UNINSTALL`, removes `.venv`/caches, and **keeps your database, backups
  and workspace files** unless you explicitly type `DELETE-DATA`.
- Inno route: Windows Settings → Apps → AI LIFE RESCUE → Uninstall; it asks
  before deleting data (default: keep).
- Ollama and its models are separate; remove via Windows Settings if wanted.

## Upgrade

Extract the new zip over the old folder (or run the newer installer), then
double-click `setup-and-run.bat`. Database, backups and `.venv` are kept;
a timestamped DB backup is made before startup. Check the version badge
(top-left, e.g. `v12.0`) and hard-refresh the browser (Ctrl+F5).

## Troubleshooting

| Symptom | Fix |
|---|---|
| "Python not found" / old Python | Install Python 3.11+ from python.org, tick "Add python.exe to PATH", re-run. |
| "Port 8000 is used by another program" | Close that program, or the old app window, then re-run. If AI LIFE RESCUE is already running, the launcher just opens the browser. |
| Browser didn't open | Wait for "Uvicorn running", then open http://127.0.0.1:8000 manually. |
| "Local AI (Ollama) did not respond" | Open the Ollama app; check the model selector shows an installed model (`llama3.2:3b` recommended). The Dashboard wizard shows exactly what is missing. |
| SmartScreen warning (future .exe) | Expected while unsigned: More info → Run anyway. Only do this for a file you got from the owner. |
