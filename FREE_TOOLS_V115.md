# Free Safety + Media Tools (v11.5) — everything local, zero cost

## 🛟 Recovery page — Account Recovery Assistant
Guided hacked-account recovery for Gmail/Google, Facebook, WhatsApp,
Instagram, YouTube. Official links only, checklist saved on this PC.
Never asks for passwords/codes. See ACCOUNT_RECOVERY_ASSISTANT.md.

## 🛡 Safety page
- **🚨 Emergency**: tel:999 call button (Bangladesh), emergency message
  drafts (English + Bangla), location-share steps. **Never auto-calls.**
- **🕵 Scam/phishing checker**: paste a message/link → risk score + signals
  (OTP asks, urgency, lookalike domains, shorteners, IP links...).
  Heuristics only; it never visits the link and cannot guarantee safety.
- **🔑 Password strength**: score/entropy/tips. Password is never stored,
  logged, or echoed.
- **🛡 Digital safety checklist**: 12 items, progress saved locally.
- **👨‍👩‍👧 Emergency contacts**: existing local contacts, shown with tap-to-call.
- **🪪 Document expiry reminders**: name + expiry date + remind-days,
  status ok/expiring_soon/expired. Document numbers are rejected.
- **🔊 Bangla voice notes**: browser voice (free, device-dependent),
  edge-tts (free, online, not bundled), Piper (free, offline, not bundled),
  plus a test button. No Bangla voice is bundled; PC quality unverified
  until tested.

## 🎨 Studio additions
- **Video maker (prompt + picture)**: your picture (or local placeholder
  art) + caption → ffmpeg Ken Burns zoom MP4, 9:16/16:9/1:1, 2–30s.
  **Not AI video generation.**
- **Image edit (basic)**: resize, rotate, flip, grayscale,
  brightness/contrast/saturation, crop, text overlay (Pillow).
- **Video edit (ffmpeg)**: trim, merge (2–10 clips), burn subtitles
  (.srt/.ass/.vtt), resize 9:16/16:9/1:1 with padding, mute, replace audio.
- If ffmpeg is missing, video tools return an honest "blocked" message —
  install free ffmpeg from ffmpeg.org. Nothing is ever faked.

## API
Safety: `POST /api/v115/safety/scam-check`,
`POST /api/v115/safety/password-strength`,
`GET/POST /api/v115/safety/checklist`,
`GET/POST/DELETE /api/v115/safety/documents`,
`GET /api/v115/safety/voice-notes`,
`POST /api/v115/safety/emergency-draft`.
Media: `GET /api/v115/media/status`,
`POST /api/v115/media/image-edit`, `POST /api/v115/media/video-maker`,
`POST /api/v115/media/video-trim|video-merge|video-subtitles|video-resize|video-audio`.
All require login. Tests: tests/test_v115_account_recovery.py (8) +
tests/test_v115_free_tools.py (12).
