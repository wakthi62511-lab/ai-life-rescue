# Threat Model — v10.3
Assets: local DB (chat/memory/tasks), uploaded files, session/CSRF tokens, env API keys, backups, user trust.
Actors: malicious website (CSRF/DNS-rebinding/SSRF), malicious uploaded file, prompt-injection via fetched pages, local unauthorized user, credential thief, supply-chain compromise, license abuser [future], DoS.
Boundaries: browser↔localhost API; app↔Ollama (127.0.0.1:11434); app↔internet (search/fetch, optional cloud provider env-key); app↔filesystem sandbox; MCP subprocess (admin+confirm).
Mitigations [FACT]: auth+CSRF+origin+host allowlist, SSRF safe_get, untrusted-content labelling in research/multi-agent prompts, permission gates for sensitive actions, upload caps/types, env-only secrets, rate limits, body cap, audit logs, backup validation/rollback.
Residual risks: local malware with user privileges can read DB/files (no at-rest encryption); small local model may follow injected instructions despite labelling — dangerous actions still need confirm/permission; chunked-body cap partial; no MFA. [ASSUMPTION] Single-user local threat model; multi-user/hosted use needs new review.
