@echo off
setlocal EnableExtensions EnableDelayedExpansion
chcp 65001 >nul
title AI Life Rescue v12.4.1 - Uninstall
REM v12.4.1: no parenthesized blocks, CRLF line endings required.
REM Your data is NEVER deleted unless you type DELETE-DATA below.
cd /d "%~dp0"
if not exist "backend\main.py" if exist "ai-life-rescue\backend\main.py" cd /d "%~dp0ai-life-rescue"
if exist "backend\main.py" goto :project_ok
echo [ERROR] backend\main.py not found in: %CD%
echo Run uninstall.bat INSIDE the AI LIFE RESCUE folder.
echo Nothing was changed.
pause
exit /b 1
:project_ok
echo ============================================================
echo  AI LIFE RESCUE v12.4.1 - Uninstall
echo  Folder: %CD%
echo ============================================================
echo(
echo First close the app window with Ctrl+C if it is still running.
echo(
echo This will remove the .venv folder and __pycache__ folders.
echo The .venv can be recreated later by setup-and-run.bat.
echo(
echo This will KEEP your database, backups and workspace files,
echo unless you choose DELETE-DATA below.
echo(
set "CONFIRM="
set /p "CONFIRM=Type UNINSTALL to continue, anything else to cancel: "
if /i "%CONFIRM%"=="UNINSTALL" goto :remove_env
echo Cancelled. Nothing was changed.
pause
exit /b 0
:remove_env
if not exist ".venv" goto :clean_cache
echo Removing .venv ...
rmdir /s /q ".venv"
if not exist ".venv" goto :clean_cache
echo [WARNING] .venv could not be fully removed.
echo Is the app still running? Close it and run again.
:clean_cache
for /d /r %%D in (__pycache__) do @if exist "%%D" rmdir /s /q "%%D" 2>nul
echo Program environment removed.
echo(
echo Your data is still here: ai_life_rescue.db, backups, workspace_files
set "DATA="
set /p "DATA=Type DELETE-DATA to permanently delete your data, or press Enter to keep it: "
if /i "%DATA%"=="DELETE-DATA" goto :delete_data
echo Data kept. Reinstalling later will reuse it.
goto :done
:delete_data
if exist "ai_life_rescue.db" del /q "ai_life_rescue.db"
if exist "ai_life_rescue.db-wal" del /q "ai_life_rescue.db-wal"
if exist "ai_life_rescue.db-shm" del /q "ai_life_rescue.db-shm"
if exist "backups" rmdir /s /q "backups"
if exist "workspace_files" rmdir /s /q "workspace_files"
echo Your data was deleted as requested. This cannot be undone.
:done
echo(
echo Done. You may now delete this folder if you wish.
echo Ollama and its models are separate.
pause
endlocal
