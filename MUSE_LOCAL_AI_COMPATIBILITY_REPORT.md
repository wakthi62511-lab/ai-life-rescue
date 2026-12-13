# Muse Local AI Compatibility Report
Date: 2026-12-12 · Investigation only, no config changed.

## Verdict: NOT SUPPORTED — Muse cannot run on a local Ollama model
Verified from Muse docs (`~/docs/muse.md`): Muse runs on Meta's Muse model family (Muse Spark / Muse Wonder) in Meta's cloud, on its own dedicated computer (a Linux VM that persists between conversations — not Wakthi's Windows PC). Docs state there is **no model setting** to point the user to. A grep of `~/docs/` for Ollama / custom provider / local model found **no custom-provider or local-model configuration documented**.

| Question | Answer |
|---|---|
| Muse itself on locally hosted model? | **No** |
| Connect Muse to Ollama? | **No supported setting** |
| Custom model providers? | **Not documented / not available** |
| OpenAI-compatible endpoint config? | **No** (that exists in AI Life Rescue, not Muse) |
| Local model as Muse's primary brain? | **No** |
| Coding/agent/terminal with local model inside Muse? | **No** — those run on Muse Spark/Wonder cloud |
| Features requiring cloud? | The model itself, browser, connectors, Feed, scheduling runtime |
| Muse offline after setup? | **No** — needs internet + Meta cloud |

## Why
Muse is a hosted personal agent: model inference, memory, browser and VM are Meta-side. There is no BYO-model/BYO-key brain setting. Exposing Wakthi's PC Ollama to Muse via a tunnel/connector is technically imaginable but **not recommended**: it would expose a local service publicly, create security risk, and still would not replace Muse's brain — at best Muse could call it as a tool.

## Closest alternative (recommended)
1. **Muse (cloud)** for agent work: coding, outreach, research, orchestration.
2. **AI Life Rescue (local)** on Wakthi's PC powered by local Ollama — fully his infrastructure.
3. **OpenCode / local tools on his PC** sharing the same Ollama engine for local coding assistance.
This gives independence for the product he owns, while Muse remains the cloud agent.
