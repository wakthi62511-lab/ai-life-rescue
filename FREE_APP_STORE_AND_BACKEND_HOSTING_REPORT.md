# AI Life Rescue — Free App Stores + Free Backend Hosting (No Card)

Checked: 13 Dec 2026. Rule: $0 only, no card, no paid verification.
Current state: landing + PWA live at https://ai-life-rescue.pages.dev/ (Cloudflare Pages),
code public at https://github.com/wakthi62511-lab/ai-life-rescue, Render blocked in
practice by a $1 card-verification dialog, app itself is FastAPI + SQLite + local Ollama.

## Honest verdict first

No free store + free host gives a ChatGPT-style "download on every device and it just
runs" experience today. The closest $0 stack is:

1. **PWA install (already live)** — the one route that works on Android, iPhone, iPad,
   Windows, Mac with no store, no fee, no review. This must be the main "Download" button.
2. **Android APK built free with PWABuilder/Bubblewrap**, hosted on GitHub Releases +
   itch.io, linked from the landing — for users who want a real download file.
3. **Microsoft Store (now free)** for Windows PC/laptop users.
4. **Backend: Railway Free** to run the existing FastAPI app unchanged this week;
   **Cloudflare Workers + D1** as the long-term no-sleep home after an API rewrite.
5. **AI in cloud cannot be Ollama** on any free host (not enough RAM/GPU). Cloud AI =
   free-tier API / bring-your-own-key / honestly labelled fallback. Local Ollama stays
   the Windows-download advantage.

## Part 1 — Free app store alternatives

| Route | Cost | Devices reached | Catch |
|---|---|---|---|
| PWA install (Add to Home Screen / Install button) | $0 | Android, iOS, iPad, Windows, Mac | User must tap install from browser; no store discovery |
| Direct APK download (GitHub Releases, own site) | $0 | Android | "Unknown app" warnings; 2027 verification problem below |
| itch.io project page | $0 to publish | Android/Windows/Mac downloads + browser | Game-leaning audience, thin discovery; revenue share you choose (10% default, can be 0%) |
| Microsoft Store | $0 registration (new flow) | Windows PC/laptop | Government ID + selfie verification; start only at storedeveloper.microsoft.com |
| Samsung Galaxy Store | No fee listed | Samsung phones/tablets | Commercial seller status even for free apps; ID + bank details |
| Huawei AppGallery | No fee listed | Huawei phones (no Play) | ID + bank card identity check; HMS differences |
| Uptodown / Aptoide | Free to publish (per 2026 comparisons) | Android | Small trust/discovery; verify current terms before submitting |
| F-Droid | $0 | Android | Fully open-source only, F-Droid builds from source, no proprietary SDKs; slow review; TWA wrapper may not qualify |
| Amazon Appstore | $0 developer account | **Fire tablets/TV only** | Amazon ended Appstore on Android phones 20 Aug 2025 — useless for phone users, skip |
| Google Play | $25 one-time | Android | Not free; also 12-tester/14-day closed test for new personal accounts |
| Apple App Store | $99/year | iPhone/iPad | No free route; EU alternative marketplaces don't help Bangladesh/global users. PWA is the iOS answer |

Sources: Amazon free account + Fire-only scope
(https://developer.amazon.com/docs/reports-promo/payments-understand.html,
https://developer.amazon.com/docs/app-submission/submitting-apps-to-amazon-appstore.html);
free-route comparison incl. Samsung/Huawei/F-Droid
(https://appmama.app/blog/publish-android-app-for-free-without-google-play,
https://developers.softonic.com/articles/alternatives-to-google-play-for-publishing-android-apps/);
Microsoft free registration (https://learn.microsoft.com/en-us/windows/uwp/publish/opening-a-developer-account,
https://learn.microsoft.com/en-us/windows/apps/publish/whats-new-individual-developer);
itch.io free publishing (https://playtested.guide/make-games/guides/publish-on-itch-io/).

### ⚠️ 2027 Android verification — plan around it

Google's Android developer verification rolls out globally from Jan 2027 to all
countries and install sources, sideloaded APKs included. Full distribution outside
Play = $25 one-time + identity verification; free limited distribution = max 50
devices. Unverified installs will need a painful "advanced flow" (developer mode,
24-hour wait, biometric confirm). Practical deadline ~1 Mar 2027.
Sources: https://developer.android.com/developer-verification/guides/faq,
https://appmama.app/blog/android-developer-verification

**Meaning for us:** direct-APK distribution is a short-term bridge, not the future.
PWA install is not affected — another reason PWA is the main product surface, and
the $25 Play/ADC fee becomes a "pay from first revenue" item, not a now item.

### Building the APK for $0

PWABuilder (Microsoft, free) or Bubblewrap CLI turns the live PWA into a signed
Android TWA package (APK/AAB) in the browser; tools are free, only Play submission
costs $25. Needs: valid manifest + service worker (done), HTTPS (done), Digital
Asset Links file on the domain, and the signing keystore kept safe forever.
Source: https://pwas.app/blog/how-to-turn-a-pwa-into-an-apk

## Part 2 — Free backend hosting, no card

| Host | Free offer | Card? | Sleep | Fit for existing FastAPI |
|---|---|---|---|---|
| **Railway Free** | $5 usage/month recurring, 1 project/3 services, ≤1 vCPU/0.5 GB RAM each, 0.5 GB volume | **No** | Sleeps after 5–10 min idle, wakes on request; stops when $5 used up | **Best now** — runs Docker/FastAPI unchanged |
| **Cloudflare Workers + Pages Functions + D1** | 100k requests/day, 10 ms CPU/request, D1 SQLite 5 GB, 5M row reads/day | **No** | **Never sleeps** | Needs API rewrite to JS/TS (10 ms CPU cap); long-term best |
| Supabase Free | Postgres 500 MB, Auth 50k MAU, storage 1 GB, edge functions | No | Pauses after ~7 idle days | Database/auth layer only, not the FastAPI host |
| SnapDeploy / Zeabur / Back4App | Small free containers, no card (per Dec 2026 comparisons) | No | Sleep ~15 min | Possible, but young/small platforms — trust risk |
| Render Free | 750 hrs/month, 512 MB | Docs say no, **but our actual deploy demanded $1 card verification** | 15 min, ~1 min wake | Blocked for us in practice |
| PythonAnywhere Beginner | 1 web app, 512 MiB disk | No | Monthly renewal | FastAPI only via ASGI beta; outbound internet allowlist breaks research/AI calls |
| Vercel Hobby | Serverless functions | No | Per-request | Personal/non-commercial restriction — wrong for a SaaS |
| Koyeb, Fly.io, Oracle, Google Cloud, AWS, Azure | Various free tiers | **Yes** (Koyeb $29 hold) | — | Excluded by no-card rule |

Sources: Railway official free-plan doc (https://docs.railway.com/pricing/free-plan);
Dec 2026 free-hosting comparisons (https://snapdeploy.dev/state-of-free-hosting,
https://gregale.dev/articles/free-fastapi-hosting, https://fastero.com/blog/free-python-hosting);
Cloudflare limits (https://stacksfree.com/blog/cloudflare-workers-free-tier-guide-2026/);
Supabase limits (https://www.byteportal.tech/blogs/supabase-free-tier/).

### Hard limits nobody can wish away at $0

- **Ollama/llama3.2:3b cannot run on any free host** (0.5 GB RAM class). Cloud chat
  needs a free-tier AI API, user-supplied key, or labelled non-AI fallback.
- **Sleeping backends** (Railway/Render class) mean first visit after idle is slow.
  Only Cloudflare Workers class avoids sleep, at the cost of a rewrite + CPU cap.
- **SQLite file on ephemeral disk = data loss.** Use Railway volume (0.5 GB) with
  backups, or move data to Supabase Postgres / Cloudflare D1.
- Free quotas stop the app when exhausted (Railway $5, Workers 100k/day) — honest
  "beta seats limited" copy already on the landing covers this.

## Recommended $0 plan (in order)

1. **Now:** landing "Download" = PWA install for every device (done, verify on a real
   Android + iPhone). Keep Windows zip as the full-power local option.
2. **This week:** deploy existing FastAPI to **Railway Free** (GitHub sign-in, no
   card), SQLite on the 0.5 GB volume + scheduled backup export; point PWA login/chat
   at it; cloud AI via free-tier API/BYOK with honest labelling. Expect sleep/wake.
3. **This week:** build signed APK with PWABuilder, publish on GitHub Releases +
   itch.io, add "Android APK" download button. Keep keystore backed up.
4. **Next:** Microsoft Store free account (Wakthi ID + selfie) + PWA package for
   Windows users. Samsung/Huawei only if ID/bank verification is acceptable.
5. **Later, from first revenue:** $25 Google Play/ADC verification (before Mar 2027
   pressure), Apple $99/year only if iOS demand proves it, paid always-on backend.
6. **Long-term:** migrate core API to Cloudflare Workers + D1 for no-sleep, no-card,
   ChatGPT-like instant open on every device.

## What needs Wakthi (browser/account steps, parent agent)

- Railway sign-up (GitHub/Google) — no card should be asked; stop if one is.
- PWABuilder package generation + keystore safekeeping decision.
- Microsoft Store individual account: government ID + selfie (his step only).
- itch.io account if APK page wanted there.
- Real-device PWA install test (Android + iPhone) before announcing "download".
