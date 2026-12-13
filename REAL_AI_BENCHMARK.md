# REAL AI BENCHMARK — status 2026-12-12

50 prompts ready (10 categories x 5) in validate_windows.py; count verified by test.
Mock results are NOT counted here.

Owner-PC real evidence so far (owner screenshot 2026-12-12): Ollama 0.40.22,
llama3.2:3b (2.0 GB) + qwen3.5:4b present, llama3.2:3b 100% GPU, direct short stream
first-token 0.13s total 1.3s (Bangla greeting), direct long stream first-token 0.06s
total 18.1s (7-day plan). App-level chat/memory/benchmark: PENDING (app was not running).

Run (only after quick validation passes, owner approval): validate-windows.ps1 -Benchmark
or `python validate_windows.py --benchmark`. Then REAL_AI_50_PROMPT_BENCHMARK.md is
generated from actual responses; each answer still needs Pass/Partial/Fail review —
answered is not automatically correct.
