# WINDOWS 11 INSTALLATION v10.2
1. Download ai-life-rescue-FIXED-v10.2.zip to Downloads. 2. Old app window Ctrl+C. 3. PowerShell:
Expand-Archive "$env:USERPROFILE\Downloads\ai-life-rescue-FIXED-v10.2.zip" "$env:USERPROFILE\Downloads\ai-life-rescue-FIXED-v2" -Force; cd $env:USERPROFILE\Downloads\ai-life-rescue-FIXED-v2; .venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
4. Open http://127.0.0.1:8000 Ctrl+F5 badge v10.2. Or double-click run.bat (health/port check, opens browser if already running). Port busy: stop old app first. DB/.venv preserved (zip excludes both).
Acceptance: Who are you? / fetch GPT-4 URL / AI news December 12 2026 / CSV upload in Builders Data Analyst.
