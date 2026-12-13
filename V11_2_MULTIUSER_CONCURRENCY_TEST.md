# v11.2 Multi-User Concurrency Test (2026-12-12)
Two disposable accounts (admin + invited user) ran concurrently
(ThreadPoolExecutor, 2 workers): each created 4 conversations, sent identity
messages, saved 4 memory entries, uploaded a file and created a share link
per conversation. Result: all operations succeeded; afterwards neither
user's conversation list or memory contained the other's tagged data, and
direct cross-user conversation access returned 404 for all 8 conversations.
Limitations: TestClient in-process (not real network sockets), 2 users only,
identity-path generation (no Ollama in VM). Login/backup concurrency under
load NOT VERIFIED.
