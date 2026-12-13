# Privacy Readiness — v10.3
[FACT] Local-first: data in local SQLite + workspace_files; no telemetry/analytics code found; no secret collection; logs exclude content/headers/body.
[FACT] External flows only when used: web search/fetch (queries/URLs to Bing/DuckDuckGo/SearXNG-if-configured and fetched sites), optional cloud AI provider if owner sets env key (prompts sent to that provider), optional SMTP if configured. Ollama is local.
[FACT] Memory export exists (/api/v9/memory/export); memory delete/edit exists; backup/restore admin+confirm.
[NOT IMPLEMENTED] Full account/data deletion endpoint, formal privacy policy page, consent UI for cloud provider, data-retention controls. Required before selling/beta with strangers: privacy notice (PRIVATE_BETA_PLAN), export+delete completeness check.
Never secretly collect data; never use customer data for marketing without permission.
