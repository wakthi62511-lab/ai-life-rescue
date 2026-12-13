# Account Recovery Assistant (v11.5)

Guided help to recover a hacked account through each platform's **official**
recovery flow. Open the **Recovery** page in AI LIFE RESCUE (🛟 in the sidebar).

## Platforms covered
- Gmail / Google Account
- Facebook
- WhatsApp
- Instagram
- YouTube Channel

Each guide has: official links only, what to prepare before starting,
step-by-step actions to do on the official page/app, what to do after you
are back in, and a checklist whose progress is saved only on this PC
(item ticks only — no account identifiers).

## Safety rules (built in, tested)
- **Never** enter your password, one-time code (OTP), PIN, or recovery code
  into AI LIFE RESCUE. The API rejects payloads containing such fields.
- Codes go only on the official app/site you opened yourself.
- Nobody can "hack back" your account. Anyone offering recovery for money
  is a scammer — recovery through official pages is free.
- Only Google/Meta/WhatsApp can restore access. This assistant guides you;
  it cannot log in for you and does not guarantee recovery.

## API
- `GET /api/v115/recovery/platforms` — list + safety warnings + progress
- `GET /api/v115/recovery/{gmail|facebook|whatsapp|instagram|youtube}`
- `POST /api/v115/recovery/{platform}/checklist` — `{"item": id, "done": bool}`
- `POST /api/v115/recovery/{platform}/reset`

All endpoints require login. Official-link domains are allowlisted and
asserted by `tests/test_v115_account_recovery.py`.

## Official starting points
- Google: https://accounts.google.com/signin/recovery
- Facebook: https://www.facebook.com/hacked
- WhatsApp: https://faq.whatsapp.com/ (re-register in the app with your SIM)
- Instagram: https://www.instagram.com/hacked/
- YouTube: https://support.google.com/youtube/answer/76187?hl=en
