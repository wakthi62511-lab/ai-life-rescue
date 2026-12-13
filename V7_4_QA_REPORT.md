# AI LIFE RESCUE v7.4 — Final QA Report (2026-12-12, Linux VM)

## Independent QA finding: 167 passed, 6 failed (backup/restore/readonly)
All 6 passed in this writable workspace; root cause was environment-dependent:

**Root cause:** `BACKUP_DIR` defaulted to `ROOT.parent/ai-life-rescue-backups`
(outside the project). In a read-only QA/extracted location that directory
cannot be created/opened, so backup creation, auto-backup, restore and
trigger-rejection tests failed with raw OSError/sqlite "unable to open".
Also `tests/test_hardening.py` set `ALR_BACKUP_DIR` via `setdefault` at module
import — after conftest had already imported the app, so it never took effect.

## Fixes (no security weakening)
1. `backend/hardening.py`: `get_backup_dir()` probes writability
   (mkdir + write-probe) and falls back: configured dir → `ROOT/backups` →
   system temp. Backup validation, trigger/view rejection, admin-escalation
   guard, containment check all unchanged.
2. `make_db_backup()` closes src/dst handles in `finally`.
3. Admin backup/list/restore, p0 auto-backup, phase3 backup all use
   `get_backup_dir()` dynamically.
4. `tests/conftest.py`: isolated `ALR_BACKUP_DIR` temp dir set before app import.
5. Hardening/security-verify tests write crafted backups via `get_backup_dir()`.
6. New regression test: uncreatable backup dir falls back to writable dir.
7. Badge v7.3 → v7.4.

## Verified (actually executed, Linux VM, Python 3.12)
- Readonly simulation `ALR_BACKUP_DIR=/proc/readonly-backups` → fell back to writable dir.
- 6 named backup tests + identity: included in targeted run
  (hardening/p0/phase3/phase4/security_verify/v71/identity): **77 passed**.
- Identity tests: **12/12 passed** (within above).
- Full suite `.venv/bin/python -m pytest tests/ -q`: **174 passed**, 1 warning, 45.77s.
- `node --check frontend/app.js` OK; `compileall backend` OK.
- Backup creation, restore (confirm guard, traversal rejection),
  trigger-backup rejection, malformed-backup rejection, admin-escalation
  guard: all passing in suite.

## Not claimed
- No Windows validation executed here. No real Ollama validation here
  (VM has none; owner-PC results from earlier sessions are separate).
- Verdict: READY WITH DOCUMENTED LIMITATIONS (local use).
