# Conversation Sharing Security (v11)
- Token: `secrets.token_urlsafe(32)` (256-bit), only SHA-256 hash stored. Read-only GET `/api/v11/shared/{token}` + `/share/{token}` page; no auth needed for that path only, everything else still 401.
- Private by default; creation needs explicit confirm + privacy warning in UI. Revoke-all per conversation; revoked/invalid -> 404.
- Shared payload: title + role/content/created only. No user id, uploads, memory, prompts, or keys.
- Honest scope: on localhost the link works only on this machine. Public sharing requires owner-approved HTTPS deployment (domain/hosting not free-assumed).
