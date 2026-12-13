@echo off
setlocal EnableExtensions EnableDelayedExpansion
chcp 65001 >nul
title AI Life Rescue - Validation (double-click me)
REM Self-locate: no need to open PowerShell or cd anywhere.
cd /d "%~dp0"
if not exist "validate_windows.py" if exist "ai-life-rescue\validate_windows.py" cd /d "%~dp0ai-life-rescue"
if not exist "validate_windows.py" (
  echo [ERROR] validate_windows.py not found in: %CD%
  echo Re-extract the FULL ai-life-rescue.zip, then double-click RUN-VALIDATION.bat
  echo inside the extracted folder. Nothing was changed.
  pause
  exit /b 1
)
echo Project folder: %CD%
echo ============================================================
echo  AI LIFE RESCUE - QUICK VALIDATION (no 50-prompt benchmark)
echo  App http://127.0.0.1:8000   Ollama http://127.0.0.1:11434
echo ============================================================
echo.

REM Pick Python: project .venv first, then py launcher, then python.
set "PYEXE="
if exist "%CD%\.venv\Scripts\python.exe" set "PYEXE=%CD%\.venv\Scripts\python.exe"
if not defined PYEXE where py >nul 2>nul && set "PYEXE=py -3"
if not defined PYEXE where python >nul 2>nul && set "PYEXE=python"
if not defined PYEXE (
  echo [ERROR] Python not found. Run setup-and-run.bat first
  echo ^(it explains Python install^), then double-click this file again.
  pause
  exit /b 1
)
echo Python: %PYEXE%
%PYEXE% --version

where ollama >nul 2>nul
if errorlevel 1 (
  echo [WARNING] ollama command not found in PATH.
  echo Install/start Ollama: https://ollama.com/download
) else (
  ollama --version
  ollama list
)
curl -s -m 5 "http://127.0.0.1:11434/api/tags" > "%TEMP%\alr_tags.json" 2>nul
if errorlevel 1 (
  echo [WARNING] Ollama API not reachable at 127.0.0.1:11434 - open the Ollama app.
) else (
  findstr /C:"llama3.2:3b" "%TEMP%\alr_tags.json" >nul 2>nul
  if errorlevel 1 ( echo [WARNING] Model llama3.2:3b not found. Run: ollama pull llama3.2:3b ) else ( echo Ollama OK, model llama3.2:3b found. )
)

REM App check; start it safely if needed (only if .venv already set up).
curl -s -m 3 "http://127.0.0.1:8000/api/health" > "%TEMP%\alr_health.json" 2>nul
if not errorlevel 1 findstr /C:"ok" "%TEMP%\alr_health.json" >nul 2>nul
if not errorlevel 1 goto :app_ok
echo App is NOT running - trying to start it safely...
if not exist "%CD%\.venv\Scripts\python.exe" (
  echo [ERROR] App not set up yet ^(no .venv^).
  echo Double-click setup-and-run.bat in this folder first, wait for the
  echo browser to open, then double-click RUN-VALIDATION.bat again.
  pause
  exit /b 1
)
set "OLLAMA_MODEL=llama3.2:3b"
set "OLLAMA_TIMEOUT=600"
set "OLLAMA_STREAM_IDLE_TIMEOUT=180"
start "AI Life Rescue App" /min cmd /c "cd /d ""%CD%"" & "".venv\Scripts\python.exe"" -m uvicorn backend.main:app --host 127.0.0.1 --port 8000"
echo Waiting for app to start (up to 30 seconds)...
set /a TRIES=0
:wait_app
timeout /t 2 /nobreak >nul
curl -s -m 3 "http://127.0.0.1:8000/api/health" > "%TEMP%\alr_health.json" 2>nul
if not errorlevel 1 findstr /C:"ok" "%TEMP%\alr_health.json" >nul 2>nul
if not errorlevel 1 goto :app_started
set /a TRIES+=1
if !TRIES! LSS 15 goto :wait_app
echo [ERROR] App did not start. Double-click setup-and-run.bat and read its error,
echo then run this validation again. Your database was not changed.
pause
exit /b 1
:app_started
echo App started OK.
goto :run_validation
:app_ok
echo App already running OK.

:run_validation
echo.
echo Running QUICK validation. It will ask your app username/password
echo ^(password is NOT stored^). Benchmark is NOT run.
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%CD%\validate-windows.ps1" -Quick
set "RC=%ERRORLEVEL%"
echo.
if exist "%CD%\validation-results.json" (
  echo Results saved: %CD%\validation-results.json
  echo Send that file back for scoring. It contains no password.
) else (
  echo [WARNING] validation-results.json was not created - read errors above.
)
echo Validation exit code: %RC%
pause
endlocal
