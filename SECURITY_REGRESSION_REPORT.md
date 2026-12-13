# SECURITY REGRESSION REPORT
Isolated: 125/125 pytest, JS syntax OK, compile OK, pip-audit no known vulnerabilities (2026-12-12 VM run). Covers auth/invite/isolation/CSRF/CSP no-unsafe-inline/SSRF/path/upload/backup/MCP admin/crisis/rate-limit.
Owner script adds unauth /api/memory blocked check. Remaining: no HTTPS/MFA, pen test not done, proxy-mode SSRF pinning partial, crisis keyword-based. Localhost only; do not expose 8000/11434.
