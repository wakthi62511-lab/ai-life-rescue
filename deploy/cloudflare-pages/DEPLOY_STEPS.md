# AI LIFE RESCUE — Cloudflare Pages landing deploy pack

Prepared 13 Dec 2026. **Nothing published yet.** This pack is the public
landing site only (static HTML). The FastAPI app itself cannot run on
Cloudflare Pages — Pages hosts static files; the app backend needs a
separate host later. Do not claim the full app is live from this deploy.

## Why Cloudflare Pages (and not Render right now)
- Render Free asked for a card + temporary $1 authorization at deploy time
  (verified in browser 13 Dec 2026), even with the Free instance selected.
  Wakthi has no card route, so Render is blocked for now.
- Cloudflare Pages Free: email-only signup, **no credit card**, unlimited
  static bandwidth, 500 builds/month, 20,000 files/site, 25 MiB/file,
  free `*.pages.dev` subdomain with HTTPS, commercial use allowed
  (checked against 2026 vendor-doc summaries, 13 Dec 2026 — re-verify at signup).

## What is in this pack
`site/` — ready to publish as-is, no build step:
- `index.html` — landing (features, plans, 2-month early access, honest
  limits, feedback CTA to GitHub Issues)
- `privacy.html`, `terms.html` — beta drafts (legal review pending)
- `404.html`, `_headers` (security headers), `robots.txt`
- No tracking, no analytics, no external assets, no localhost links.

GitHub repo: https://github.com/wakthi62511-lab/ai-life-rescue (public)

## IMPORTANT first step — get this folder into the GitHub repo
The repo currently has the v12.0 code; this `deploy/cloudflare-pages/`
folder is new and must be pushed/uploaded to the repo first, otherwise
Cloudflare's Git build cannot find the output directory.
Options for the parent agent / Wakthi:
1. Browser: GitHub repo → Add file → Upload files → upload the
   `deploy/cloudflare-pages/` folder contents preserving paths, commit to `main`.
2. Or skip Git for today: Cloudflare **Direct Upload** (drag-and-drop the
   `site` folder / `ai-life-rescue-landing-site.zip`). Note: a Direct Upload
   project cannot later switch to Git integration — create a new project then.

## Sign-in + deploy steps for Wakthi (about 5 minutes, no card)
1. Go to https://dash.cloudflare.com and **Sign up** with
   wakthi62511@gmail.com (email + password only — if it asks for a card,
   stop and tell Muse; do not enter any card).
2. Open the verification email from Cloudflare and click the verify link.
3. In the dashboard left menu: **Workers & Pages → Create → Pages →
   Connect to Git**.
4. Choose **GitHub**, authorize Cloudflare, and select only the
   `wakthi62511-lab/ai-life-rescue` repository.
5. **Begin setup** with exactly these settings:
   - Project name: `ai-life-rescue`  → address `ai-life-rescue.pages.dev`
     (if taken, try `ai-life-rescue-app`, then `ailiferescue`)
   - Production branch: `main`
   - Framework preset: **None**
   - Build command: *(leave empty)*
   - Build output directory: `deploy/cloudflare-pages/site`
   - Root directory: *(leave empty / `/`)*
6. Click **Save and Deploy**. Wait for the build to finish (static site,
   usually under a minute).
7. Open the `*.pages.dev` link it gives you. Check: landing loads,
   Privacy and Terms links work, feedback button opens GitHub Issues.
8. Send the live link to Muse. Muse will verify it and then start the
   marketing posts (Product Hunt, Indie Hackers, Peerlist, Reddit, DEV,
   Facebook, TikTok) with that link — approval-first, one tap each.

## After deploy
- Every push to `main` auto-redeploys the landing (500 builds/month free).
- To update copy: edit `site/index.html` in the repo and push.
- Later, when a backend host exists, point the "Get early access" CTA to
  the real app URL and open registration. Until then the CTA goes to
  GitHub — honest beta, no fake signup.
- Custom domain later only if bought with approval; `pages.dev` is free.

## Honest limits
- Landing only — no login, no AI, no database on Pages.
- Privacy/Terms are beta drafts, legal review pending.
- Premium $9.99/mo is a hypothesis; payments not activated, revenue $0.
- Free-plan limits can change; re-check at signup. If Cloudflare ever
  asks for a card on the free plan, stop — do not pay.
