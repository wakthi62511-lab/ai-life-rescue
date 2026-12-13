# Hardware & Model Recommendation
Date: 2026-12-12 · Hardware: Windows, AMD RX 580 8GB VRAM, 16GB RAM.

## llama3.2:3b (~2.0GB download)
Good: fast chat, basic Bangla/Banglish, summaries, planning drafts, low RAM. Weak: coding quality, agent/tool-calling reliability, long-context reasoning, complex Bangla. Verdict: **right first model** — proves the pipeline cheaply.

## Free alternatives (download only with owner approval)
| Model | Size (Q4) | Strength | Caveat |
|---|---|---|---|
| qwen2.5-coder:7b | ~4.7GB | best local coding at this size | slower, fills VRAM |
| qwen2.5:7b | ~4.7GB | general + multilingual/Bangla better | slower than 3B |
| llama3.1:8b | ~4.9GB | reasoning, 128k context claim | tight on 8GB with context |
| deepseek-r1:7b | ~4.7GB | reasoning chains | verbose, slower, weaker Bangla |

## AMD caveat
RX 580 is older GCN; Ollama GPU acceleration on Windows/AMD (ROCm/Vulkan) is limited vs NVIDIA CUDA — expect partial CPU fallback and modest tokens/sec, especially 7B+. 3B will feel usable; 7B usable for non-real-time tasks. Keep context modest (4k–8k) to fit VRAM. Close heavy apps while inferring.
