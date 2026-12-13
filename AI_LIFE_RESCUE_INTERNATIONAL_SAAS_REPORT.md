# AI LIFE RESCUE — International SaaS Report (v12.0, 13 Dec 2026)

## Audit (existing preserved)
v11.9 audited: FastAPI+SQLite, 8,537 backend lines, auth (PBKDF2, hashed
sessions, CSRF, rate limits, host allowlist incl. trycloudflare), invite-only
registration after first admin, Ollama local AI + labelled fallbacks,
research with fetched sources, recovery/safety/tools/video. Backup taken
pre-v12.0. Nothing rebuilt or removed.

## Implemented in v12.0
- Freemium tiers: Free / Early Access (60 days) / Premium $9.99 / Pro $19.99
  (prices = hypotheses, NOT for sale; payments NOT activated, revenue $0).
- Early access: auto-granted on first subscription touch while seats remain
  (admin cap, default 100), no card, no auto-charge, expiry downgrades to
  Free, admin extend/plan/suspend, expiry visible via API.
- Fair-use usage tracking + gate (daily/monthly per plan, 429 at limit,
  suspended accounts 403).
- Admin analytics: users total/new 7d, DAU/WAU/MAU (usage-based), by-plan,
  AI usage total, feedback count, revenue $0 honest note.
- Public landing /landing + privacy/terms beta drafts (legal review pending),
  public /api/v120/plans.
- Registration stays invite-only by design (abuse control) until public
  hosting + email verification are decided — opening it is an owner decision.

## Free hosting research (Dec 2026 snapshots, verify before relying)
- Cloudflare Pages: unlimited static, 500 builds/mo, commercial OK,
  pages.dev — best for landing. Workers 100k req/day, 10ms CPU — cannot run
  FastAPI/Ollama. Vercel Hobby = non-commercial only; Netlify similar caps.
- Render Free: runs FastAPI, 512MB, sleeps 15min (~1min wake), ephemeral
  disk (SQLite lost), 750h/mo, no card — best free backend demo.
- Database: Neon free (0.5-1GB, 100 CU-h, scale-to-zero, no card) or
  Supabase free (500MB, pauses after 1wk idle, 50k MAU auth). Current app
  uses SQLite; Postgres migration is future work, not done.
- GitHub: code + CI free. Auth: existing built-in (no new service needed).
- Recommended $0 stack: Cloudflare Pages landing (ai-life-rescue.pages.dev
  if available) + Render free backend demo + Neon when Postgres migration
  happens. Ollama cannot run free in cloud — public AI = free-tier/BYOK/
  labelled fallback only. NEVER promise unlimited free AI.
- Deploy pack: deploy/free-public/ (render.yaml, Dockerfile.public, tunnel).
  NOT deployed: needs GitHub repo + Render/Cloudflare sign-in (owner steps);
  Render account created 13 Dec, email verification pending at last check.

## Payments research (not activated)
Paddle / Polar = merchant-of-record candidates for a Bangladesh seller
(tax handled, subscriptions, global customers); Stripe/PayPal eligibility
for BD is limited — verify at signup. Activation needs owner approval,
identity verification and a verified payout route. No accounts created,
no charges, no fake confirmations.

## Revenue streams (ranked)
Premium subscriptions > AI credits > team plans > disclosed affiliates >
enterprise licensing. No data sales, no deceptive subscriptions.

## Security
Existing: hashed passwords/sessions, CSRF, rate limiting, host allowlist,
upload magic-bytes, per-user isolation tests, audit log. New: admin-only
server-side checks on all /admin endpoints, usage gate, suspension.
Gaps: no MFA, HTTPS only via host/tunnel, pen test not done, GDPR legal
review pending, email verification not wired. Never claim perfect security.

## Marketing
marketing/international/ + existing marketing/ pack. LinkedIn and YouTube
EXCLUDED by owner rule. Nothing published.

## Known limitations / blockers
Public URL BLOCKED on owner GitHub/Render/Cloudflare steps; free cloud AI
capacity limited (BYOK option exists in providers); SQLite not multi-instance;
installer unsigned; owner-PC verification of v12.0 pending.
