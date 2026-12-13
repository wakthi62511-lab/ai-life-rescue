# Security

Invite-only registration, PBKDF2 passwords, session revoke, CSRF on writes,
rate limiting, CSP/nosniff/frame-deny headers, same-origin CORS guard,
SSRF guard (DNS-rebinding pinned fetch, private/metadata IP rejection),
path traversal containment, upload type/size limits, MCP admin+confirm,
secret-storage refusal, prompt-injection flagging (untrusted content is
data only), crisis detection EN+Bangla before model, backup validation
(trigger/view rejection, admin-escalation guard), audit logs without
secrets. Localhost bind by default. NOT ready for public deployment:
no HTTPS/MFA/external pen test. Never store secrets in source/chat.
