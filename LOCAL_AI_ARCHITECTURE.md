# Local AI Architecture
Date: 2026-12-12

```
Wakthi Windows PC (RX 580 8GB, 16GB RAM)
├── Ollama  http://127.0.0.1:11434   (localhost only, never public)
│     └── llama3.2:3b (+ optional 7B models later, owner-approved)
├── AI Life Rescue  http://127.0.0.1:8000
│     └── orchestration · memory · isolation · permissions · crisis-first · Bangla
└── OpenCode / local tools
      └── same Ollama engine for local coding help

Meta cloud
└── Muse (Muse Spark/Wonder) — agent work, outreach, research
      └── cannot use the PC's Ollama as its brain (no such setting)
```

Sharing: AI Life Rescue + OpenCode share one Ollama; concurrent heavy requests queue/slow each other on 8GB VRAM. Muse stays separate cloud. No tunnel exposing 11434/8000 — security rule.
