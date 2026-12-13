# v11.2 Database Recovery Test (2026-12-12)
Executed on disposable test DB:
- journal_mode=WAL confirmed; integrity_check=ok; busy_timeout 30s;
  foreign_keys=ON in connection helpers. No FK constraints declared in most
  table schemas (ownership enforced in queries; adding FKs to existing DBs
  was judged unsafe without a dedicated migration project — documented, not
  attempted).
- Backup create + validate + restore under live WAL: 200 (v11.1 fix holds).
- Corrupt backups: garbage file and truncated SQLite-header file both now
  rejected HTTP 400 (truncated previously 500 — fixed), app healthy after.
- Pre-v11 backup (conversation/share tables dropped) restore: schema
  self-heals via idempotent ensures; conversations endpoint 200 (fixed).
- Restore guards retained: required tables, admin presence, trigger/view
  rejection, no-new-admin privilege-escalation guard, rollback backup.
- NOT VERIFIED: interrupted restore mid-write, concurrent backup during
  heavy write load, disk-full behaviour.
