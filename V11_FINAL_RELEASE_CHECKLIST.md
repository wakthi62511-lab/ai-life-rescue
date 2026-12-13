# Final Release Checklist v11.1
[x] Backup before audit (~/workspace/ai-life-rescue-backup-v111-before.zip)
[x] Route inventory 165 paths/189 ops; unauth matrix; invalid-input sweep no 5xx
[x] Cross-user/admin/share/session negative tests
[x] DB recovery disposable; corrupt/traversal rejected; restore fixed
[x] pip-audit -r requirements.txt clean; compileall; node --check
[x] Full regression 270/270 (V11_REGRESSION_TEST_REPORT.md)
[ ] Owner Windows v11.1 install check
[ ] External pen test / HTTPS / MFA / signed installer (pre-public)
Verdict gate: READY FOR CONTROLLED PRIVATE BETA if regression green; NOT production.
