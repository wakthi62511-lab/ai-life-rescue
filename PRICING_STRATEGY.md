# Pricing Strategy — AI LIFE RESCUE
Date: 2026-12-12 · Product version at writing: v10.1 (10.1.0) · Status: STRATEGY ONLY — no code, license enforcement, payment, account creation, or selling implemented in this phase. Final QA was running in parallel; re-verify counts/verdict after QA.
Labels: **[FACT]** verified from project files/live tests or cited source · **[ASSUMPTION]** untested belief · **[RECOMMENDATION]** proposal needing owner approval · **[UNKNOWN]** must verify before launch.

## Principle [RECOMMENDATION]
Local features have ~zero marginal cost to owner → do NOT force subscription for local-only use. Charge for: license+updates+support (one-time/annual), optional cloud convenience, setup help, business/team features. Prices below are [ASSUMPTION] ranges to validate with beta users + competitor check before finalizing — NOT final.
## Tiers (real feature mapping only)
- FREE TRIAL 30 days: full product, no card, no auto-charge (see FREE_TRIAL_SPECIFICATION.md).
- STARTER [ASSUMPTION $29–49 one-time or $5–7/mo]: core chat/research/memory/tasks/data, 1 device, community support, updates 12 months if one-time.
- PROFESSIONAL [ASSUMPTION $79–129 one-time or $12–19/mo]: multi-agent workflows, automation, builders, priority support, 2 devices, all updates while subscribed / 24mo one-time.
- PREMIUM [ASSUMPTION $149–249 / $24–39/mo]: advanced workflows + integrations that actually ship, onboarding call, 3 devices. Only launch when integrations are real.
- BUSINESS [ASSUMPTION custom/$49+/mo]: team/admin, shared workspace, SLA support. Only after multi-user is production-grade (currently invite-only local auth, not team SaaS).
## Revenue models evaluated
One-time (best fit local-first, simple, no churn pressure; needs new sales/paid major upgrades) · Subscription (recurring, only justified with cloud/updates/support value) · Annual license+updates (recommended hybrid) · Paid installation/configuration ($30–100, good early revenue, time cost) · Premium support · Optional integrations/modules · Business edition.
**Recommendation:** launch = 30-day trial → one-time Starter/Pro license incl. 12mo updates → optional annual renewal for updates/support. Add subscription only if/when cloud features exist.
## Validation before pricing final
10 beta users willingness-to-pay interviews, competitor prices (desktop AI assistants/agent tools), payment fees (see PAYMENT_PROVIDER_RESEARCH.md: MoR ~5%+$0.50), refund rate assumption 5–10% [ASSUMPTION], support time per customer.

---
## v2 update — 2026-12-12 (v10.2, 252/252 QA reproduced)
Labels: [FACT] verified/cited · [ASSUMPTION] untested · [RECOMMENDATION] needs owner approval · [UNKNOWN] verify before launch. STRATEGY ONLY: no code, payment, license enforcement, trial restriction, account creation, publishing or selling in this phase.
### Hypothesis test: $9 / $19 / $49 per month
Competitor anchors Dec 2026 [FACT cited in COMPETITOR_ANALYSIS.md]: ChatGPT/Claude/Perplexity entry ≈$20/mo WITH frontier cloud models included; BYOK/local desktop apps are mostly one-time (TypingMind $39–99, BoltAI $99–199, Msty $149/yr or $349) or free open-source (Jan, Cherry Studio, AnythingLLM).
- $9 Starter: plausible ONLY if cloud model usage is capped/BYOK/local — at $9 with owner-paid cloud inference, heavy users lose money. As local/BYOK tier it undercuts $20 suites but competes with free apps; value must be workflows/research/agents, not chat.
- $19 Professional: equals frontier suites that include models — hard sell unless (a) includes decent cloud allowance, or (b) proven agent/research workflows save hours. [ASSUMPTION] conversion risk high.
- $49 Business: no team/admin/SLA exists today [FACT] — do NOT sell until built; price itself is normal for team AI.
[RECOMMENDATION] Preferred launch pricing to validate: 30-day trial → Starter $49 one-time (or $9/mo), Professional $99 one-time incl. 12mo updates (or $19/mo with cloud credits capped), Business $49/seat/mo later. Never promise unlimited owner-paid AI; local/BYOK = unlimited, cloud = credits. Validate with 10 beta WTP interviews + fake-door pricing page test before finalizing.
Feature limits by real cost: devices 1/2/5, cloud credits 0-capped/higher/team pool, support community/priority/SLA, updates 12mo/while-subscribed, agents core/all/team-shared. Do not cripple local core features artificially.
