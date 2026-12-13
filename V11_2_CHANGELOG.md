# v11.2 Changelog (2026-12-12)
- Share links expire after 30 days (migration backfills legacy links);
  expired/revoked links 404; expiry shown in API + UI confirm.
- Corrupt/truncated backup restore: HTTP 400 instead of 500.
- Restore of pre-v11 backups re-runs v8/v9/v11 schema ensures (no missing
  conversation/share tables).
- Audit-log limit clamped 1-500 in code.
- Windows launcher titles v10 -> v11.2.
- Version 11.2.0 / badge v11.2; +5 deployment-reliability tests (275 total);
  API test matrix regenerated (165 paths / 189 ops).
