# Play Store readiness (TWA) — v12.5

The app is now an installable PWA from its own origin (not only the
Cloudflare landing): `/manifest.webmanifest` (icons, shortcuts,
screenshots), `/sw.js` (app-shell cache; API never cached), installable
on Android/Chrome, iOS (Add to Home Screen), Windows/macOS.

## Trusted Web Activity (Play Store) route — honest status

NOT submitted. Play Console needs a developer account (one-time $25 fee
paid by the owner — never charged by the app) and identity verification;
that is the owner's decision/step. Free alternative that works today:
PWA install + APK sideload via PWABuilder/Bubblewrap.

When the owner approves Play submission:
1. Build the TWA with Bubblewrap/PWABuilder against the production URL
   (package name e.g. `app.ailiferescue.twa`).
2. Set env on the server: `ALR_ANDROID_PACKAGE=<package>` and
   `ALR_ANDROID_SHA256=<signing cert SHA-256 fingerprint>`.
   `/.well-known/assetlinks.json` then serves the Digital Asset Links
   file automatically (404 with instructions until configured — no fake
   fingerprint is ever shipped).
3. Replace placeholder screenshots in `frontend/screenshots/` with
   current-UI captures (mobile 390x844, desktop 1280x800 already sized).
4. Privacy policy / terms URLs must be the production ones; data-safety
   form must declare: account email, prompts sent to free AI providers
   (Pollinations/OVH) when used, no ads, no sale of data.

## Social login + email env (free, owner creates the apps)
- Google: console.cloud.google.com → OAuth client (Web) → redirect
  `https://<host>/api/auth/oauth/google/callback` → set
  `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`.
- Facebook: developers.facebook.com → Facebook Login → redirect
  `https://<host>/api/auth/oauth/facebook/callback` → set
  `FACEBOOK_CLIENT_ID`, `FACEBOOK_CLIENT_SECRET`.
- Email: `SMTP_HOST/PORT/USER/PASSWORD/FROM` (Gmail free App Password),
  optional `ALR_FEEDBACK_EMAIL`. Until set, both are honestly disabled
  in UI/status; password login and in-app feedback always work.
- Optional `ALR_PUBLIC_BASE_URL=https://<host>` if behind a proxy so
  OAuth redirect URIs are exact.
