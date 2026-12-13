"""AI LIFE RESCUE v11.5 — Account Recovery Assistant.

Guided, official-channel recovery help for a hacked Gmail/Google, Facebook,
WhatsApp, Instagram, or YouTube account.

Hard safety rules (enforced by tests):
- Official platform links ONLY (allowlisted domains, https).
- This feature NEVER asks for, accepts, or stores a password, one-time code,
  PIN, recovery code, or ID document. Checklist payloads containing such
  fields are rejected.
- No hacking, no bypass, no "recovery service" — only the platform's own
  recovery flow, done by the account owner on the official site/app.
- Checklist progress is stored per local user in the settings table
  (item ids + done flags only — no account identifiers).
"""
from fastapi import APIRouter, HTTPException, Request

from backend.hardening import db, now, uid, audit
from backend.version import VERSION, BADGE

router = APIRouter(tags=["v11.5-account-recovery"])

OFFICIAL_DOMAINS = {
    "accounts.google.com", "myaccount.google.com", "support.google.com",
    "www.facebook.com", "facebook.com",
    "faq.whatsapp.com", "www.whatsapp.com",
    "www.instagram.com", "help.instagram.com",
    "www.youtube.com", "studio.youtube.com",
}

NEVER_SHARE = [
    "Never type your password, one-time code (OTP), PIN, or recovery code into AI LIFE RESCUE or any chat — this assistant will never ask for them.",
    "Never pay anyone who promises to 'hack back' or recover your account for money — that is a scam. Recovery is free through the official pages below.",
    "Real support never asks for your password or code by phone, email, WhatsApp, or social media.",
    "Only enter codes on the official app/site you opened yourself — never on a page sent to you by a stranger.",
]

SCAM_RED_FLAGS = [
    "Someone messages you offering recovery for a fee, gift cards, or crypto.",
    "A page that looks like the login page but the address is not the official domain.",
    "A 'support agent' asking for your password, OTP, or screen-sharing / remote-access app.",
    "Urgency threats: 'pay now or your account is deleted forever'.",
]

# Checklist item ids are stable; labels shown in UI. No identifiers stored.
def _checklist(*pairs):
    return [{"id": i, "label": label} for i, label in pairs]

PLATFORMS = {
    "gmail": {
        "name": "Gmail / Google Account",
        "icon": "✉️",
        "summary": "A hacked Gmail means the whole Google Account (Drive, Photos, YouTube) may be at risk — secure it first.",
        "official_links": [
            {"label": "Google Account Recovery (official)", "url": "https://accounts.google.com/signin/recovery"},
            {"label": "Secure a hacked Google Account (Google Help)", "url": "https://support.google.com/accounts/answer/6294825?hl=en"},
            {"label": "Google Account security settings", "url": "https://myaccount.google.com/security"},
        ],
        "before": [
            "Use a device, browser, and place (home Wi-Fi) where you signed in before — Google trusts familiar signals.",
            "Have your recovery phone / recovery email nearby if you still control them.",
            "Remember roughly when you created the account and your last password you are sure about — answer recovery questions as accurately as you can; 'don't know' guesses can hurt.",
        ],
        "steps": [
            "Open the official Google Account Recovery page and enter your email address.",
            "Answer Google's questions on that page only. If a code is sent, type it only on that Google page.",
            "When Google lets you in, set a NEW strong password you have never used anywhere else.",
            "In security settings: sign out devices you don't recognise, check recovery phone/email are yours, remove third-party access you don't recognise.",
            "Turn on 2-Step Verification.",
            "Check Gmail settings for attacker changes: forwarding address, filters, 'send as' addresses, and deleted mail.",
        ],
        "after": [
            "Change the password anywhere else you reused the old one.",
            "Warn contacts if scam mail was sent from your account.",
            "If money/banking was involved, contact your bank and local authorities.",
            "Run a trusted antivirus scan on your devices.",
        ],
        "checklist": _checklist(
            ("familiar_device", "I am on a device/browser/place I used before"),
            ("recovery_opened", "I opened the official Google recovery page"),
            ("new_password", "I set a new unique password"),
            ("devices_signed_out", "I signed out unknown devices"),
            ("recovery_info_checked", "Recovery phone/email are mine"),
            ("two_step_on", "2-Step Verification is ON"),
            ("gmail_settings_checked", "Gmail forwarding/filters checked"),
        ),
    },
    "facebook": {
        "name": "Facebook",
        "icon": "📘",
        "summary": "Meta's own compromised-account flow is facebook.com/hacked — use a device you logged in from before.",
        "official_links": [
            {"label": "Facebook hacked-account recovery (official)", "url": "https://www.facebook.com/hacked"},
            {"label": "Find your account (official)", "url": "https://www.facebook.com/login/identify"},
        ],
        "before": [
            "Use a phone/computer you have logged in to Facebook from before.",
            "Check your OLD email inbox: if the hacker changed your email, Facebook sends the previous address a link to reverse the change.",
            "Have a government ID ready only if Meta's official flow asks for identity verification — upload it only inside that flow.",
        ],
        "steps": [
            "Go to facebook.com/hacked and choose that your account is compromised; follow Meta's steps.",
            "If you still receive Facebook codes by email/text, use 'Forgot password?' on the official login screen.",
            "If you no longer control the email/phone, use facebook.com/login/identify, find your account, then choose 'No longer have access to these?'",
            "Complete any identity check (ID or video selfie) only inside Meta's official flow.",
            "Once back in: change password, log out sessions you don't recognise (Accounts Centre → Password and security → Where you're logged in), remove emails/phones that aren't yours.",
            "Turn on two-factor authentication.",
        ],
        "after": [
            "Check Pages, ad accounts, and linked Instagram accounts for unknown admins — remove them.",
            "Delete scam posts/messages sent as you and warn friends not to click links sent from your account.",
            "Review apps/websites connected to your Facebook and remove unknown ones.",
        ],
        "checklist": _checklist(
            ("familiar_device", "I am on a device I used for Facebook before"),
            ("old_email_checked", "I checked my old email for Facebook's reverse-change message"),
            ("hacked_page_opened", "I opened facebook.com/hacked"),
            ("new_password", "I set a new unique password"),
            ("sessions_logged_out", "Unknown sessions logged out"),
            ("contact_info_clean", "Only my email/phone are on the account"),
            ("two_factor_on", "Two-factor authentication is ON"),
        ),
    },
    "whatsapp": {
        "name": "WhatsApp",
        "icon": "💬",
        "summary": "WhatsApp accounts are tied to your phone number/SIM. Re-registering with your SIM logs the other device out.",
        "official_links": [
            {"label": "WhatsApp account security tips (official FAQ)", "url": "https://faq.whatsapp.com/1095301557782068/?helpref=faq_content&cms_platform=iphone"},
            {"label": "WhatsApp Help Centre (official)", "url": "https://faq.whatsapp.com/"},
        ],
        "before": [
            "If your phone/SIM was stolen: call your mobile provider first, block the SIM, and get a new SIM with the SAME number. WhatsApp cannot recover an account without that number's SIM.",
            "Never share the 6-digit registration code with anyone — WhatsApp staff will never ask for it. If someone asks, they are trying to steal your account.",
            "Warn family/friends through another channel: a hijacked WhatsApp is often used to ask contacts for money.",
        ],
        "steps": [
            "Open WhatsApp on your phone and register again with your own number; enter the SMS code only inside the WhatsApp app.",
            "If you see 'Your phone number was registered on a new device', follow the on-screen recovery steps in the app.",
            "If a two-step verification PIN/password you didn't set blocks you, use 'Forgot PIN?' in the app and the reset email if you added one; otherwise WhatsApp may require a waiting period — nobody can bypass it for you.",
            "Once back in, check Linked Devices and log out every device you don't recognise.",
            "Turn on two-step verification (Settings → Account → Two-step verification) and add a recovery email.",
        ],
        "after": [
            "Tell contacts the account is back under your control; ask them to ignore money requests sent during the takeover.",
            "Check profile photo/name/status for attacker changes.",
            "Turn on fingerprint/face lock for WhatsApp.",
        ],
        "checklist": _checklist(
            ("sim_secured", "My SIM/number is under my control (provider contacted if stolen)"),
            ("contacts_warned", "I warned contacts about possible scam messages"),
            ("reregistered", "I re-registered WhatsApp with my number in the official app"),
            ("linked_devices_clean", "Unknown linked devices logged out"),
            ("two_step_on", "Two-step verification is ON with my PIN/password + email"),
            ("profile_checked", "Profile name/photo checked"),
        ),
    },
    "instagram": {
        "name": "Instagram",
        "icon": "📸",
        "summary": "Instagram's official hacked-account page is instagram.com/hacked.",
        "official_links": [
            {"label": "Instagram hacked-account recovery (official)", "url": "https://www.instagram.com/hacked/"},
            {"label": "Recover and secure a hacked Instagram profile (Help Centre)", "url": "https://help.instagram.com/iphone-app/149494825257596"},
            {"label": "Secure your Instagram account (Help Centre)", "url": "https://help.instagram.com/369001149843369"},
        ],
        "before": [
            "Check your email for a message from security@mail.instagram.com — if your email was changed, it may contain a 'secure my account' option to undo it.",
            "Secure your email account first: anyone who reads your email can reset your Instagram.",
            "Ask a friend to screenshot your current username/profile in case the hacker changed it.",
        ],
        "steps": [
            "Go to instagram.com/hacked in your browser and follow Meta's steps.",
            "Or on the login screen tap 'Forgot password?', enter username/email/phone, and request a login link.",
            "If that fails, choose 'Can't reset your password?' / 'I can't access this email or phone number' and follow the support/identity-verification flow (video selfie or ID) only inside the official app/site.",
            "Once back in: change password, confirm your email/phone are correct, remove unknown linked accounts in Accounts Centre.",
            "Turn on two-factor authentication and revoke third-party apps you don't recognise.",
        ],
        "after": [
            "Delete scam posts/stories/DMs sent as you and warn followers.",
            "Check bio link and profile details for attacker changes.",
            "If it is a professional account, check Meta Business Suite for unknown people/business managers.",
        ],
        "checklist": _checklist(
            ("email_secured", "My email account is secured first"),
            ("security_email_checked", "I checked for Instagram's security email"),
            ("hacked_page_opened", "I opened instagram.com/hacked"),
            ("new_password", "I set a new unique password"),
            ("contact_info_clean", "My email/phone are correct on the account"),
            ("two_factor_on", "Two-factor authentication is ON"),
            ("apps_revoked", "Unknown third-party apps revoked"),
        ),
    },
    "youtube": {
        "name": "YouTube Channel",
        "icon": "▶️",
        "summary": "A hacked channel means its Google Account is compromised — recover the Google Account first, then clean the channel.",
        "official_links": [
            {"label": "Recover a hacked YouTube channel (YouTube Help)", "url": "https://support.google.com/youtube/answer/76187?hl=en"},
            {"label": "Google Account Recovery (official)", "url": "https://accounts.google.com/signin/recovery"},
            {"label": "YouTube Studio", "url": "https://studio.youtube.com/"},
        ],
        "before": [
            "Act fast: YouTube says hacked-channel support is limited to incidents within roughly the past 9 months.",
            "Note what changed (channel name, handle, videos, permissions) with screenshots for your own records.",
            "Every channel manager/owner must secure their own Google Account too.",
        ],
        "steps": [
            "Recover/secure the Google Account linked to the channel (use the Gmail/Google guide in this assistant).",
            "Open YouTube Help's hacked-channel page and use its hacked-channel assistant / cleanup guidance.",
            "In YouTube Studio, review unusual activity, delete videos you didn't upload, and restore channel name/handle/branding.",
            "Remove unknown users from channel permissions / Brand Account; keep only people you trust at the lowest needed level.",
            "If the channel was terminated after the hack, appeal using the form linked in the email YouTube sent, after recovering the Google Account.",
            "Turn on 2-Step Verification for every account with channel access.",
        ],
        "after": [
            "Check AdSense and monetisation settings are still yours.",
            "Post a community update telling viewers the channel is back and to ignore scam links/videos from the takeover.",
            "Use a separate email for the channel from your everyday email where practical.",
        ],
        "checklist": _checklist(
            ("google_secured", "Linked Google Account recovered and secured"),
            ("help_page_opened", "I opened YouTube Help's hacked-channel page"),
            ("unknown_videos_removed", "Videos I didn't upload removed/reviewed"),
            ("permissions_clean", "Unknown channel users removed"),
            ("branding_restored", "Channel name/handle/branding restored"),
            ("two_step_on", "2-Step Verification ON for all channel accounts"),
        ),
    },
}

FORBIDDEN_FIELDS = {
    "password", "passwd", "otp", "code", "pin", "recovery_code",
    "verification_code", "token", "secret", "id_document", "nid",
}


def _guide(platform: str) -> dict:
    g = PLATFORMS.get(platform)
    if not g:
        raise HTTPException(404, "unknown platform")
    return g


def _progress(platform: str) -> dict:
    c = db()
    try:
        rows = c.execute(
            "SELECT key, value FROM settings WHERE key LIKE ?",
            (f"{uid()}:recovery:{platform}:%",)).fetchall()
    finally:
        c.close()
    done = {r["key"].rsplit(":", 1)[-1] for r in rows if r["value"] == "1"}
    items = _guide(platform)["checklist"]
    return {
        "platform": platform,
        "done": sorted(done),
        "total": len(items),
        "completed": sum(1 for i in items if i["id"] in done),
    }


@router.get("/api/v115/recovery/platforms")
def recovery_platforms():
    return {
        "version": VERSION, "badge": BADGE,
        "title": "Account Recovery Assistant",
        "promise": "Guided recovery through each platform's OFFICIAL pages only. "
                   "This assistant never asks for your password or codes, and cannot hack an account back.",
        "never_share": NEVER_SHARE,
        "scam_red_flags": SCAM_RED_FLAGS,
        "platforms": [
            {"id": pid, "name": g["name"], "icon": g["icon"],
             "summary": g["summary"], "progress": _progress(pid)}
            for pid, g in PLATFORMS.items()
        ],
    }


@router.get("/api/v115/recovery/{platform}")
def recovery_guide(platform: str):
    g = _guide(platform)
    return {
        "id": platform, "name": g["name"], "icon": g["icon"],
        "summary": g["summary"],
        "official_links": g["official_links"],
        "before": g["before"], "steps": g["steps"], "after": g["after"],
        "checklist": g["checklist"],
        "never_share": NEVER_SHARE,
        "scam_red_flags": SCAM_RED_FLAGS,
        "progress": _progress(platform),
        "honest_limit": "Only the platform (Google/Meta/WhatsApp) can restore access. "
                        "AI LIFE RESCUE guides you; it cannot log in for you or guarantee recovery.",
    }


@router.post("/api/v115/recovery/{platform}/checklist")
async def recovery_checklist(platform: str, request: Request):
    g = _guide(platform)
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(400, "JSON body required")
    if not isinstance(body, dict):
        raise HTTPException(400, "JSON object required")
    bad = FORBIDDEN_FIELDS & {str(k).lower() for k in body}
    if bad:
        raise HTTPException(
            400, "Never send passwords or codes here. This assistant does not "
                 "accept or store them — enter codes only on the official platform page.")
    item = body.get("item")
    done = body.get("done")
    if item not in {i["id"] for i in g["checklist"]}:
        raise HTTPException(400, "unknown checklist item")
    if not isinstance(done, bool):
        raise HTTPException(400, "done must be true or false")
    key = f"{uid()}:recovery:{platform}:{item}"
    c = db()
    if done:
        c.execute("INSERT INTO settings VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                  (key, "1"))
    else:
        c.execute("DELETE FROM settings WHERE key=?", (key,))
    c.commit(); c.close()
    audit("recovery_checklist", f"{platform}:{item}:{'done' if done else 'undone'}")
    return {"ok": True, "progress": _progress(platform), "updated_at": now()}


@router.post("/api/v115/recovery/{platform}/reset")
def recovery_reset(platform: str):
    _guide(platform)
    c = db()
    c.execute("DELETE FROM settings WHERE key LIKE ?",
              (f"{uid()}:recovery:{platform}:%",))
    c.commit(); c.close()
    return {"ok": True, "progress": _progress(platform)}
