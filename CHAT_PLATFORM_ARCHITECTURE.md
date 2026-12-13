# Chat Platform Architecture (v11)
Own branding/implementation, interaction patterns inspired by modern chat UIs; no proprietary assets copied.
- Backend `backend/v11.py` router on existing FastAPI+SQLite. Tables: conversations, conv_messages, conv_shares (token SHA-256 hash only), chat_uploads. Legacy single `chat` history migrates once into an 'Imported history' conversation per user; original rows preserved.
- Generation path: crisis screen -> identity guard -> Ember provider (env key, free-window guard) -> Ollama local -> honest offline message. Conversation history (last 12) + relevant memory + attachment text (labelled untrusted) form context.
- All private endpoints behind existing auth+CSRF+rate-limit middleware; per-user isolation on every query.
