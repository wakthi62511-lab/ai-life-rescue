# Chat Feature Test Report (v11)
`tests/test_v11_chat_platform.py` — 6 tests: badge/models; conversation CRUD+search+rename+delete-confirm; edit (assistant edit rejected) + regenerate; share public read-only + revoke + private 401; uploads txt/docx/png extraction + exe/fake-pdf/fake-png/oversize rejected + attachment context; memory clear + frontend tokens.
Generation in VM tests uses identity path (no Ollama in VM); real-model chat verified previously on owner PC, v11 owner-PC check pending. Mobile layout CSS present, not device-tested — NOT TESTED on real phone.
