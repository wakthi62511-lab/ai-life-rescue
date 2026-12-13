@echo off
setlocal EnableExtensions EnableDelayedExpansion
chcp 65001 >nul
title AI Life Rescue v12.6.0 - Setup and Run
REM v12.6.0 fix: no parenthesized blocks anywhere in this file.
REM An unescaped closing parenthesis inside a block ended the block
REM early in v11.3 and caused: . was unexpected at this time
REM This file must keep CRLF line endings for cmd.exe labels.
cd /d "%~dp0"
if not exist "backend\main.py" if exist "ai-life-rescue\backend\main.py" cd /d "%~dp0ai-life-rescue"
if exist "backend\main.py" goto :project_ok
echo [ERROR] backend\main.py not found in: %CD%
echo This folder is not the complete project. Re-extract the zip fully,
echo then double-click setup-and-run.bat INSIDE the extracted folder.
pause
exit /b 1
:project_ok
echo Project folder: %CD%
echo ============================================================
echo  AI LIFE RESCUE v12.6.0 - Windows One-Click Setup
echo  Local only: http://127.0.0.1:8000
echo ============================================================
echo(
if exist "requirements.txt" goto :requirements_ok
echo [FIX] requirements.txt was missing - recreating pinned file...
> "requirements.txt" echo # Pinned 2026-12-12. Recreated by setup-and-run.bat if missing.
>>"requirements.txt" echo fastapi==0.167.0
>>"requirements.txt" echo uvicorn==0.56.0
>>"requirements.txt" echo requests==2.34.2
>>"requirements.txt" echo python-multipart==0.0.34
>>"requirements.txt" echo fpdf2==2.9.0
>>"requirements.txt" echo pypdf==7.3.1
>>"requirements.txt" echo playwright==1.66.0
>>"requirements.txt" echo Pillow==13.0.0
echo [FIX] requirements.txt recreated.
:requirements_ok
curl -s -m 3 "http://127.0.0.1:8000/api/health" > "%TEMP%\alr_health.json" 2>nul
if errorlevel 1 goto :port_check
findstr /C:"ok" "%TEMP%\alr_health.json" >nul 2>nul
if errorlevel 1 goto :port_check
echo App is ALREADY running at http://127.0.0.1:8000 - opening browser.
start http://127.0.0.1:8000
pause
exit /b 0
:port_check
netstat -ano | findstr /R /C:":8000 .*LISTENING" >nul 2>nul
if errorlevel 1 goto :python_find
echo [ERROR] Port 8000 is used by another program, not AI LIFE RESCUE.
echo Close that program first, then run this file again.
echo Nothing was changed.
pause
exit /b 1
:python_find
set "PYCMD="
where py >nul 2>nul
if not errorlevel 1 set "PYCMD=py -3"
if defined PYCMD goto :python_check
where python >nul 2>nul
if not errorlevel 1 set "PYCMD=python"
if defined PYCMD goto :python_check
echo [ERROR] Python not found.
echo Install Python 3.11 or newer from https://www.python.org/downloads/
echo Tick Add python.exe to PATH, then run this file again.
pause
exit /b 1
:python_check
%PYCMD% --version
if errorlevel 1 goto :python_broken
%PYCMD% -c "import sys; sys.exit(0 if sys.version_info>=(3,11) else 1)"
if not errorlevel 1 goto :venv_check
echo [ERROR] Python 3.11 or newer is required.
echo Install it from https://www.python.org/downloads/ and tick
echo Add python.exe to PATH, then run this file again.
pause
exit /b 1
:python_broken
echo [ERROR] Python found but not working. Reinstall with Add to PATH.
pause
exit /b 1
:venv_check
if exist ".venv\Scripts\python.exe" goto :venv_exists
echo Creating .venv ...
%PYCMD% -m venv .venv
if not errorlevel 1 goto :venv_verify
echo [ERROR] Could not create .venv.
pause
exit /b 1
:venv_exists
echo .venv already exists.
:venv_verify
".venv\Scripts\python.exe" --version >nul 2>nul
if not errorlevel 1 goto :install_packages
echo [FIX] .venv is broken - recreating it. Your database is NOT touched.
rmdir /s /q ".venv"
%PYCMD% -m venv .venv
if not errorlevel 1 goto :install_packages
echo [ERROR] Could not recreate .venv.
pause
exit /b 1
:install_packages
echo Installing pinned requirements...
".venv\Scripts\python.exe" -m pip install --upgrade pip -q
if not errorlevel 1 goto :pip_ready
echo [WARNING] pip upgrade failed. Continuing with existing pip.
:pip_ready
".venv\Scripts\python.exe" -m pip install -q -r "%CD%\requirements.txt"
if not errorlevel 1 goto :packages_ok
echo [ERROR] Package install failed. Check internet, then run again.
pause
exit /b 1
:packages_ok
echo Packages OK.
echo(
set "OLLAMA_URL=http://127.0.0.1:11434"
set "MODEL=llama3.2:3b"
set "OLLAMA_MODEL=llama3.2:3b"
set "OLLAMA_TIMEOUT=600"
set "OLLAMA_STREAM_IDLE_TIMEOUT=180"
set "OLLAMA_NUM_CTX=4096"
set "OLLAMA_NUM_PREDICT=512"
set "OLLAMA_KEEP_ALIVE=30m"
echo Checking Ollama at %OLLAMA_URL% ...
curl -s -m 5 "%OLLAMA_URL%/api/tags" > "%TEMP%\alr_ollama_tags.json" 2>nul
if errorlevel 1 goto :ollama_missing
findstr /C:"models" "%TEMP%\alr_ollama_tags.json" >nul 2>nul
if errorlevel 1 goto :ollama_missing
echo Ollama is running.
findstr /C:"%MODEL%" "%TEMP%\alr_ollama_tags.json" >nul 2>nul
if errorlevel 1 goto :model_missing
echo Model %MODEL% found.
goto :backup_db
:model_missing
echo Model %MODEL% is NOT installed yet. Download size is about 2 GB.
set "PULL="
set /p "PULL=Download %MODEL% now? Type Y then Enter, or just Enter to skip: "
if /i "%PULL%"=="Y" goto :model_pull
echo Skipped. Later run: ollama pull %MODEL%
goto :backup_db
:model_pull
where ollama >nul 2>nul
if not errorlevel 1 goto :model_pull_run
echo [ERROR] ollama command not found in PATH.
echo Reinstall Ollama from https://ollama.com/download
goto :backup_db
:model_pull_run
ollama pull %MODEL%
if not errorlevel 1 goto :backup_db
echo [WARNING] Model download failed. Try later: ollama pull %MODEL%
goto :backup_db
:ollama_missing
echo(
echo [WARNING] Ollama is not running.
echo 1. Install Ollama free: https://ollama.com/download
echo 2. Open the Ollama app. It runs in the tray.
echo 3. Run setup-and-run.bat again.
echo App can still start with honest fallback, not real AI.
set "CONT="
set /p "CONT=Start app anyway? Type Y then Enter, or just Enter to stop: "
if /i "%CONT%"=="Y" goto :backup_db
echo Stopped. Install and start Ollama first, then run again.
pause
exit /b 0
:backup_db
echo(
if exist "ai_life_rescue.db" goto :backup_run
echo No existing database yet - first run will create it.
goto :start_app
:backup_run
if not exist "backups" mkdir "backups"
set "STAMP="
for /f %%I in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd-HHmmss"') do set "STAMP=%%I"
if not defined STAMP set "STAMP=manual"
copy /y "ai_life_rescue.db" "backups\ai_life_rescue-backup-%STAMP%.db" >nul
if errorlevel 1 goto :backup_failed
echo DB backup saved: backups\ai_life_rescue-backup-%STAMP%.db
goto :start_app
:backup_failed
echo [WARNING] DB backup failed, app still starting.
:start_app
echo(
echo Starting AI Life Rescue v12.6.0 at http://127.0.0.1:8000
echo Browser will open when ready. Stop with Ctrl+C in this window.
echo(
start "" /min cmd /c "for /l %%i in (1,1,30) do (curl -s -m 2 http://127.0.0.1:8000/api/health | findstr /C:\"ok\" >nul && start http://127.0.0.1:8000 && exit) & timeout /t 2 /nobreak >nul"
".venv\Scripts\python.exe" -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
echo(
echo App stopped.
pause
endlocal
