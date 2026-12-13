# v11.2 Windows Installation Test (2026-12-12)
**NOT VERIFIED on clean Windows 11 in this environment (Linux VM).**
Inspected only: setup-and-run.bat / run.bat self-locate, recreate pinned
requirements.txt if missing, detect already-running instance and port-8000
conflicts, create/repair .venv, install pinned deps, check Ollama/model,
bind 127.0.0.1:8000 only. Launcher titles updated v10 -> v11.2.
Owner has run earlier versions on Windows 11 (Python 3.13.17) via the
Expand-Archive + uvicorn command; that is not a clean-machine v11.2 test.
Owner checklist: download v11.2 zip, stop old app (Ctrl+C), Expand-Archive
over Downloads\ai-life-rescue-FIXED-v2, restart uvicorn, Ctrl+F5, confirm
v11.2 badge, Who-are-you identity, research fetch, CSV upload. No signed
installer exists; SmartScreen/code-signing remain commercial blockers.
