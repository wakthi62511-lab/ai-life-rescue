# V8 Security Report (2026-12-12)
Preserved: auth/session/CSRF middleware on all /api/v8 routes, per-user
isolation (user_id on every ma_* row; cross-user run = 404), identity system
prompt on every generation, crisis screen untouched.
New controls: sensitive goals require explicit confirmation and agents only
draft (never send/publish/pay/delete); goal/context/message content treated
as untrusted data (injection flagged, cannot change agents/permissions);
secrets refused in shared context; budgets cap agent calls/time/retries
(loop prevention); context delete requires confirm; audit log on
create/run/cancel. No paid APIs, no auto model download, no public deploy.
Remaining: public deployment still NOT ready (HTTPS/MFA/pen-test).
