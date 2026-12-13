# Windows Setup

1. Download ai-life-rescue-FIXED-v9.zip, right-click -> Extract All.
2. Inside extracted folder double-click setup-and-run.bat. A black CMD
   window opens (not PowerShell); browser opens at http://127.0.0.1:8000.
3. If requirements.txt is missing the script recreates it (pinned).
4. If port 8000 busy: old app still running — Ctrl+C in its window first.
5. Validate: RUN-VALIDATION.bat (quick) — username/password of your app
   account; password is never stored. Results: validation-results.json.
6. Update to a new version: Expand-Archive the new zip over the app folder
   with -Force, restart app, Ctrl+F5. Check the version badge.
Common errors: see TROUBLESHOOTING.md.
