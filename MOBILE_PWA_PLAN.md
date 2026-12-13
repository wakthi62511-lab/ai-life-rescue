# AI LIFE RESCUE — Free Mobile App (PWA) Plan

Date: 2026-12-13 · Budget: $0 · Status: **Phase 1 implemented locally, NOT yet redeployed**
Live site today: https://ai-life-rescue.pages.dev/ (landing only, no PWA until the new zip is uploaded)

## Honest verdict first

- A **PWA (Progressive Web App)** is the correct free mobile route now: one codebase,
  installable from the browser to the home screen, full-screen, offline shell,
  no Play Store / App Store fees, no card.
- Today it installs the **landing + feedback shell**. It does **not** run the AI model
  on the phone and does not log into the Windows app. The landing says this plainly —
  never market it as "the full app on mobile" until Phase 2 ships.
- Native store apps are **not** $0: Google Play has a one-time developer fee and Apple
  has a yearly fee (verify current amounts before ever paying). Defer until revenue.

## Phase 1 — Landing PWA ✅ implemented 2026-12-13 (awaiting redeploy)

Implemented in **both** landing copies so whichever is published has it:
- `deploy/cloudflare-pages/site/` (+ rebuilt `ai-life-rescue-landing-site.zip`)
- `proactivity/ai-life-rescue-launch-fix-2026-12-13/site/` (+ rebuilt `ai-life-rescue-landing-site-v2.zip`, the download-CTA version)

What was added:
| File | Purpose |
|---|---|
| `manifest.webmanifest` | name/short_name "AI Rescue", `display: standalone`, portrait, theme/background `#0b1020`, start `/?source=pwa`, categories productivity/utilities |
| `icons/icon-192.png`, `icon-512.png` | install icons (purpose `any`) — new life-ring + diamond mark, visually checked |
| `icons/icon-maskable-512.png` | Android adaptive icon (safe-zone padded) |
| `icons/apple-touch-icon.png` (180) | iOS home-screen icon |
| `sw.js` | service worker: precaches shell, network-first navigation → cached index → `offline.html`, stale-while-revalidate static assets, **same-origin GET only** (GitHub/external never cached) |
| `offline.html` | honest offline page |
| `index.html` | theme-color, manifest/apple meta, "📱 Use it on your phone" install card, `beforeinstallprompt` Install button (Android/Chrome), iPhone Share → Add to Home Screen steps, SW registration |
| `privacy/terms/404.html` | manifest + theme meta for consistency |
| `_headers` | `sw.js` no-cache (updates never stale), manifest content-type, icons 30-day cache |

Validated locally 2026-12-13: manifest JSON parses; icon pixel sizes match manifest;
`node --check sw.js` passes; local HTTP serve returns 200 for `/`, manifest
(`application/manifest+json`), `sw.js`, `offline.html`, icons. **Not yet verified on a
real phone or on the live domain — that needs the redeploy below.**

### Redeploy (parent/browser step, ~2 min, $0)
1. Cloudflare dashboard → Workers & Pages → `ai-life-rescue` → Create deployment →
   Direct Upload → upload the **v2 zip** if the launch-fix is approved (it has the
   Download CTA + PWA), otherwise the standard zip.
2. Verify live: `https://ai-life-rescue.pages.dev/manifest.webmanifest`,
   `/sw.js`, `/icons/icon-512.png` all load; landing shows the install card.
3. Phone test: Android Chrome → Install prompt/button → opens standalone, airplane
   mode → page still opens. iPhone Safari → Share → Add to Home Screen → icon + title.
4. Only then announce "install the app" in TikTok/Facebook/Product Hunt replies.

Install notes: Chrome shows the prompt based on its own engagement heuristics — the
in-page Install button appears only when `beforeinstallprompt` fires; the manual
menu steps in the card always work. iOS has no install prompt API; manual steps only.
Every future landing change that must reach installed users: bump `CACHE` version in
`sw.js` (e.g. `alr-landing-v2`).

## Phase 2 — Real mobile web app (when a free backend host exists)

Blocked on the same thing as the web app: a public host for FastAPI (Render wanted a
card; see `deploy/free-public/FREE_PUBLIC_HOSTING.md`). When it exists:
1. Add the same manifest/icons to `frontend/`; register a **separate** app service
   worker with a hard rule: **never cache `/api/*`, auth, or user data** — cache only
   the static shell (HTML/CSS/JS/icons), network-only for everything else.
2. Mobile-first pass on the existing UI: bottom nav, ≥44px touch targets, safe-area
   insets, `viewport-fit=cover`, test at 360×640 and iPhone sizes.
3. **Offline value before AI:** ship the client-side tools in the PWA shell so the
   installed app is useful with no server — BMI, unit/currency converter, age
   calculator, Pomodoro, notes/to-do/habits in `localStorage` (exportable), scam-link
   pattern check. This is the free "best on mobile" wedge competitors' chat apps lack.
4. Web Push (free, VAPID) for medicine/habit reminders — Android + installed iOS
   (16.4+) only, opt-in, never spam. Needs the backend to send.
5. Install funnel: after first successful tool use, show the install card (not on
   first paint); measure installs via `appinstalled` + `?source=pwa` — aggregate
   counts only, no invasive tracking.

## Phase 3 — Store presence (only after revenue, not $0)

- **Android:** wrap the Phase 2 PWA as a TWA with Bubblewrap (free tool) or
  PWABuilder (free packaging) → Play Store listing (developer fee applies).
- **iOS:** PWABuilder/Capacitor (free, open source) wrapper → App Store (yearly fee,
  Mac/Xcode needed). Until then iOS = Add to Home Screen, which is fine.
- Do not pay either fee from zero revenue; PWA covers both platforms free meanwhile.

## What not to do
- Don't promise on-phone AI/Ollama, push on uninstalled iOS, or "Play Store app".
- Don't cache API responses, tokens, chats or uploads in any service worker.
- Don't buy a domain just for the app — `ai-life-rescue.pages.dev` is HTTPS and
  installable today; a custom domain is a later branding decision.
