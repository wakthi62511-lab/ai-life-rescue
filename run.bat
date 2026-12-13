@echo off
setlocal EnableExtensions
chcp 65001 >nul
title AI Life Rescue v12.5.0 - Run
REM v12.5.0: no parenthesized blocks, CRLF line endings required.
cd /d "%~dp0"
if not exist "backend\main.py" if exist "ai-life-rescue\backend\main.py" cd /d "%~dp0ai-life-rescue"
if exist "requirements.txt" goto :requirements_ok
echo [FIX] requirements.txt missing - recreating pinned file...
> "requirements.txt" echo # Pinned 2026-12-12. Recreated by run.bat if missing.
>>"requirements.txt" echo fastapi==0.167.0
>>"requirements.txt" echo uvicorn==0.56.0
>>"requirements.txt" echo requests==2.34.2
>>"requirements.txt" echo python-multipart==0.0.34
>>"requirements.txt" echo fpdf2==2.9.0
>>"requirements.txt" echo pypdf==7.3.1
>>"requirements.txt" echo playwright==1.66.0
>>"requirements.txt" echo Pillow==13.0.0
:requirements_ok
if exist ".venv\Scripts\python.exe" goto :health_check
echo No .venv yet - running full setup instead...
call "%CD%\setup-and-run.bat"
exit /b %ERRORLEVEL%
:health_check
curl -s -m 3 "http://127.0.0.1:8000/api/health" > "%TEMP%\alr_health.json" 2>nul
if errorlevel 1 goto :port_check
findstr /C:"AI LIFE RESCUE" "%TEMP%\alr_health.json" >nul 2>nul
if errorlevel 1 goto :port_check
echo App is ALREADY running at http://127.0.0.1:8000 - opening browser.
start http://127.0.0.1:8000
pause
exit /b 0
:port_check
netstat -ano | findstr /R /C:":8000 .*LISTENING" >nul 2>nul
if errorlevel 1 goto :start_app
echo [ERROR] Port 8000 is used by another program.
echo Close that program first, then run this file again.
echo Nothing was changed.
pause
exit /b 1
:start_app
set "OLLAMA_MODEL=llama3.2:3b"
set "OLLAMA_TIMEOUT=600"
set "OLLAMA_STREAM_IDLE_TIMEOUT=180"
set "OLLAMA_NUM_CTX=4096"
set "OLLAMA_NUM_PREDICT=512"
set "OLLAMA_KEEP_ALIVE=30m"
echo Starting AI LIFE RESCUE v12.5.0 at http://127.0.0.1:8000
echo Stop with Ctrl+C in this window.
start "" /min cmd /c "for /l %%i in (1,1,30) do (curl -s -m 2 http://127.0.0.1:8000/api/health | findstr /C:\"ok\" >nul && start http://127.0.0.1:8000 && exit) & timeout /t 2 /nobreak >nul"
".venv\Scripts\python.exe" -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
echo App stopped. If it crashed, the error is above.
pause
endlocal
