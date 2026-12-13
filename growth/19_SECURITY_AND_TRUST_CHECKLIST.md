# 19 Security and Trust Checklist

AI LIFE RESCUE — Growth Pack · 2026-12-13 · Phase 1–6 · No publishing/spending/production change made.
Labels: [FACT] verified in workspace/live page/cited source · [ASSUMPTION] untested · [RECOMMENDATION] needs Wakthi approval · [UNKNOWN] verify.
Standing rules applied: **NO LinkedIn, NO YouTube for AI Life Rescue** (owner rule overrides master prompt). Live offer = **first 2 months free, no card, no auto-charge** (not 30 days; changing it is a flagged decision). Revenue $0. Cloud AI currently labelled fallback, not real AI. Registration invite-only after first admin (vendaje). Railway trial 30 days/$5.


[FACT from workspace] Hashed passwords/sessions, CSRF, rate limits, host allowlist, upload magic-bytes, per-user isolation tests, audit log, usage gate, admin checks. Gaps: no MFA, pen test not done, GDPR/legal review pending, email verification not wired, SQLite single-instance, unsigned installer, beta privacy/terms.
Before scaling traffic [RECOMMENDATION]: open-registration abuse controls (rate limit, captcha decision, email verify), backup/restore drill on Railway volume, secrets rotation, dependency audit, data deletion/export path tested, incident contact, status note when Railway sleeps/expires.
Never claim certification/complete security. Recovery/safety content: official links only, never ask passwords/codes.

## Sources (checked 2026-12-13 unless dated)
- Live landing fetched 2026-12-13: https://ai-life-rescue.pages.dev/
- Live app (parent-verified 2026-12-13): https://ai-life-rescue-production.up.railway.app/ — v12.0, fallback status reported by owner.
- Workspace: README.md, KNOWN_LIMITATIONS.md, COMMERCIAL_GAP_ANALYSIS.md (2026-12-12), PRICING_STRATEGY.md, PAYMENT_PROVIDER_RESEARCH.md, AI_LIFE_RESCUE_INTERNATIONAL_SAAS_REPORT.md (2026-12-13), marketing/international/COMPETITOR_REPORT.md (2026-12-13), FREE_APP_STORE_AND_BACKEND_HOSTING_REPORT.md (2026-12-13).
- Competitor prices, verified 2026-12-12: https://aicost.tools/subscriptions/ ; checked 2026-12-03: https://whichaitopay.com/compare
- Product Hunt rules summaries of official guide, updated 2026-12-13 / checked 2026-12-12: https://www.theorbitalway.com/guides/product-and-launch/product-hunt-launch-checklist/ ; https://marketeer.pro/blog/launch-product-hunt
- Paddle/Polar BD, checked 2026-12-06 / 2026-11-29: https://founderpayouts.com/compare/polar-vs-paddle/ ; https://founderpayouts.com/guides/stripe-account-from-bangladesh/
- Railway Free official docs, crawled 2026-12-13: https://docs.railway.com/pricing/free-plan (note: older secondary sources say $1/mo Free credit; official docs now say $5/mo — verify in dashboard before planning).
No market-size, conversion, testimonial or user statistics are claimed where no source was verified.
