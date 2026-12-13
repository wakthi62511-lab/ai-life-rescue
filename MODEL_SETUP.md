# Model Setup

Install Ollama (ollama.com), then: ollama pull llama3.2:3b (2GB, good on
RX 580 8GB / 16GB RAM, owner-verified 100% GPU). Optional: qwen3.5:4b
(owner installed; try for Bangla), qwen2.5-coder for coding routing.
App discovers installed models live (GET /api/v8/models), routes by task,
falls back to another installed model, never assumes a missing model and
never auto-downloads. Chat model selector lists only installed models.
Optional Ember: set MODEL_API_KEY (Meta) or OPENROUTER_API_KEY in env —
never paste keys in chat/UI. Free window ended 15 Dec 2026 PT; paid guard
auto-pauses unless MODEL_ALLOW_PAID=1.
