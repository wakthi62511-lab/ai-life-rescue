# Payment Provider Research — AI LIFE RESCUE
Date: 2026-12-12 · Product version at writing: v10.1 (10.1.0) · Status: STRATEGY ONLY — no code, license enforcement, payment, account creation, or selling implemented in this phase. Final QA was running in parallel; re-verify counts/verdict after QA.
Labels: **[FACT]** verified from project files/live tests or cited source · **[ASSUMPTION]** untested belief · **[RECOMMENDATION]** proposal needing owner approval · **[UNKNOWN]** must verify before launch.

Checked 2026-12-12 via current secondary sources summarizing provider pages (re-verify on provider sites before signup; fees/eligibility change). Owner: Bangladesh-based seller, international customers, software, one-time+recurring, payout to BD. PayPal excluded as primary (receiving not available in BD per sources).
## Comparison [FACT as cited]
| Provider | MoR/tax | Fee | BD seller | Payout | Notes |
|---|---|---|---|---|---|
| Paddle | Yes, handles VAT/sales tax | 5%+$0.50, no monthly | Not on unsupported list (approval required) | Monthly by 15th, min $100, wire/Payoneer, $15 SWIFT if currency mismatch, ≤1.5% conversion | Software-focused, subscriptions, buyer support for payments |
| Polar | Yes | Starter 5%+$0.50 (+1.5% non-US cards), paid plans lower | Listed (Stripe Connect Express) | Manual, min $10, 7-day settlement new orgs, 4–7 business days, Stripe payout fees passed through | Developer-focused, license keys/subscriptions built-in [verify], review can hold payouts |
| Whop | Marketplace; MoR/tax remittance optional add-on | 2.7%+$0.30 domestic (US/EU/UK/CA/AU) +1.5% intl +1% FX, add-ons extra | Listed, payouts 170+ countries | Min $10, up to 5 business days, method varies by country | Owner already has Whop product live [FACT]; tax handling must be configured, not automatic |
| Gumroad | Yes since 2025 | 10%+$0.50 + card 2.9%+$0.30; Discover 30% | Bank payout listed, BDT local bank | Min $100, weekly/monthly, 7-day hold, 2–7 business days | Simplest BD payout, highest fee |
| Lemon Squeezy | Yes | 5%+$0.50 + extras | Was listed | — | **EXCLUDE: new sign-ups closed 16 Nov 2026, processing ends 31 Mar 2027** |
## Recommendation [RECOMMENDATION]
Primary: **Paddle or Polar** (true MoR = tax handled, software licensing/subscriptions). Polar if license-key flow + lower minimum matters; Paddle if mature software MoR + no intl surcharge matters (monthly payout/min $100 downside). Fallback/launch-fast: Whop (existing account) with tax add-on verified, or Gumroad for BDT simplicity despite fee. Before choosing: confirm BD approval, exact payout method to owner's bank/Payoneer, refund/chargeback policy, license-key/webhook support, and do a small real test sale+payout. BD income tax/VAT/export rules: [UNKNOWN] — local accountant required. No accounts created in this phase.
## Sources
https://founderpayouts.com/provider/paddle/ · https://founderpayouts.com/compare/polar-vs-paddle/ · https://getpaidatlas.com/country/bangladesh · https://getpaidatlas.com/guides/whop-payout-countries · https://founderpayouts.com/compare/polar-vs-gumroad/ · https://founderpayouts.com/guides/lemon-squeezy-supported-countries/

---
## v2 update — 2026-12-12 (v10.2, 252/252 QA reproduced)
Labels: [FACT] verified/cited · [ASSUMPTION] untested · [RECOMMENDATION] needs owner approval · [UNKNOWN] verify before launch. STRATEGY ONLY: no code, payment, license enforcement, trial restriction, account creation, publishing or selling in this phase.
### v2 evidence check 2026-12-12
[FACT cited] Paddle: MoR, 5%+$0.50, Bangladesh not on unsupported list / listed with approval, monthly payout min $100 by 15th, wire/Payoneer, $15 SWIFT if currency mismatch — sources: https://founderpayouts.com/provider/paddle/ · https://getpaidatlas.com/compare/paddle-vs-polar (Bangladesh: Paddle Yes, Polar Yes) · https://plivko.ta9in.com/payments/bangladesh/ (Paddle, Polar, Creem, Whop list BD). Polar: MoR 5%+$0.50 (+1.5% non-US), Stripe Connect Express payout, manual withdrawal min $10. Whop/Gumroad fallback per v1 table; Lemon Squeezy excluded (closed to new sellers 16 Nov 2026, processing ends 31 Mar 2027).
[UNKNOWN] Owner-specific approval, exact BD bank/Payoneer payout success, business-registration/tax documents required, BD income-tax/VAT treatment — verify on provider official pages + accountant + one real test sale/payout before launch. Never pretend foreign business. No accounts created.
