# PRODUCTION ACCEPTANCE — AI LIFE RESCUE (12 Dec 2026)
Run over the real HTTPS URL after owner-approved deployment
(DEPLOYMENT_RUNBOOK.md). Do not tick deployment items from local tests.

## Already verified locally (12 Dec 2026, 92/92 pytest)
- [x] Registration invite-only after admin (403 unauthenticated)
- [x] Auth login/logout, generic errors, failed-login audit w/o password
- [x] Password reset (admin token, 1h, single-use) + session revocation
- [x] User isolation + admin-only boundaries (hardening/security tests)
- [x] Persistent rate limits survive restart; CSRF enforced
- [x] Crisis detection EN + Bangla + romanised, 999 card public pre-login,
      crisis text not stored
- [x] File upload/download security, path containment, CSP no unsafe-inline
- [x] DB recovery + backup verify/restore drill on independent copy
- [x] Secure cookie flags in production env; mobile layout 390px
- [x] Health live/ready, structured logs without secrets/content

## Must pass on the real deployment (pending — cannot fake locally)
- [ ] HTTPS certificate valid for the real domain; HTTP→HTTPS redirect
- [ ] HSTS header present over HTTPS (after HTTPS verified)
- [ ] Session cookie Secure+HttpOnly+SameSite in a real browser
- [ ] Firewall verified from outside: 443 open, 8000 unreachable, SSH key-only
- [ ] First admin + second admin created; invite-only confirmed publicly
- [ ] Emergency 999 page loads pre-login over HTTPS; numbers re-verified
- [ ] Crisis EN/BN spot-check on production (card shows, nothing stored)
- [ ] Upload/download + builder preview spot-check (sandbox headers)
- [ ] Backup cron ran; newest backup verifies (`scripts/verify_backup.py`)
- [ ] Monitor cron running; test alert actually delivered (chosen channel)
- [ ] Off-box backup restored on a second machine; login + data checked
- [ ] Cert renewal proven (Caddy auto / certbot timer dry-run)
- [ ] External penetration test completed; critical findings fixed/retested
- [ ] Mobile browser (real device) login + chat + emergency page OK

## Sign-off
Owner: __________  Date: ______  Domain: ____________________
Announce publicly only when every box above is ticked with evidence.
