# Operating Cost Analysis — AI LIFE RESCUE
Date: 2026-12-12 · Product version at writing: v10.1 (10.1.0) · Status: STRATEGY ONLY — no code, license enforcement, payment, account creation, or selling implemented in this phase. Final QA was running in parallel; re-verify counts/verdict after QA.
Labels: **[FACT]** verified from project files/live tests or cited source · **[ASSUMPTION]** untested belief · **[RECOMMENDATION]** proposal needing owner approval · **[UNKNOWN]** must verify before launch.

## Cost split
Local model/chat/research fetch/data: $0 marginal to owner (customer hardware+internet) [FACT architecture]. Owner costs [ASSUMPTION estimates, verify]: domain ~$12/yr, website hosting $0–20/mo, license/account API hosting $5–25/mo, email sending $0–20/mo, code-signing certificate ~$100–400/yr [UNKNOWN exact], support time (main cost), payment fees ~5%+$0.50/sale (MoR), refunds/chargebacks ($15–20/dispute per provider sources), optional cloud AI if offered (pass-through or capped — do not bundle unlimited).
## Scenarios [ASSUMPTION — illustrative, not forecast]
10 customers × $79 = $790 gross, MoR fee ≈ $44.50, net ≈ $745 before tax/support time. 100 × $79 = $7,900, fees ≈ $445. Subscription alternative 100 × $15/mo = $1,500/mo gross, fees ≈ $125/mo. Break-even on fixed costs (~$50/mo excl. signing/support) ≈ 1 Starter sale/mo. Profitability depends on support minutes/customer + conversion — measure in beta.
## Principle
Keep fixed costs near zero until paying customers; no paid APIs mandatory; cloud features priced separately.

---
## v2 update — 2026-12-12 (v10.2, 252/252 QA reproduced)
Labels: [FACT] verified/cited · [ASSUMPTION] untested · [RECOMMENDATION] needs owner approval · [UNKNOWN] verify before launch. STRATEGY ONLY: no code, payment, license enforcement, trial restriction, account creation, publishing or selling in this phase.
### v2 economics — subscription hypothesis [ASSUMPTION model, not forecast]
Mix assumption 60% $9 / 30% $19 / 10% $49 → ARPU $16/mo. MoR fee 5%+$0.50/customer-month. Refunds 5% of gross. Support valued $2.50/customer-month [ASSUMPTION]. Hosting $20 (≤50) / $50 (100) / $150 (500). Local/BYOK inference $0 to owner; owner-paid cloud excluded — if bundled, subtract actual API cost per user (can erase $9 tier).
| Customers | Gross/mo | MoR fees | Hosting | Support value | Refunds | Operating profit/mo* |
|---:|---:|---:|---:|---:|---:|---:|
| 10 | $160 | $13 | $20 | $25 | $8 | $94 |
| 25 | $400 | $32 | $20 | $62 | $20 | $265 |
| 50 | $800 | $65 | $20 | $125 | $40 | $550 |
| 100 | $1,600 | $130 | $50 | $250 | $80 | $1,090 |
| 500 | $8,000 | $650 | $150 | $1,250 | $400 | $5,550 |
*Before tax, code-signing (~$100–400/yr [UNKNOWN]), domain/email, founder salary, churn/CAC. One-time alternative: 100 × ~$64 blended license ≈ $6,400 gross once (fees ≈$370) with near-zero serving cost — simpler early, but no recurring revenue. Break-even fixed costs ≈2–4 subscribers. Real risk is not COGS, it is acquisition + support time + churn.
