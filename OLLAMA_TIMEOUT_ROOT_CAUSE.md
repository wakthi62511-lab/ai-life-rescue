# Ollama Timeout Root Cause

Owner: read timeout=120 on longer requests; one Bangla reply succeeded; RX580 CPU-likely slow.

## Lifecycle traced
Frontend sendChat -> POST /api/chat (non-streaming, waited full generation) -> provider_generate -> pick_model (tags) -> requests.post /api/generate timeout=120 scalar. Same pattern: task run 180 (retry x2 = duplicate CPU work), phase2 ollama_generate 120 (swarm/research), stream 180 total, Ember 120/180. No keep_alive (cold load each idle period), no num_ctx/num_predict cap, no history context, memory unbounded values, parallel swarm generations thrashing CPU, sync endpoints correctly in FastAPI threadpool (event loop not blocked) but each held a thread + Ollama queue.

## Root cause
Scalar 120s timeout killed healthy slow CPU generation; non-streaming UI gave no tokens/progress until done, so it looked hung then failed.

## Fix (backend/ollama_client.py)
- timeout=(connect 5, read OLLAMA_TIMEOUT default 600)
- Streaming idle timeout OLLAMA_STREAM_IDLE_TIMEOUT=180 (between bytes, not total)
- Frontend true token streaming + elapsed timer + Stop (client abort; model may finish in background — honest)
- Single-flight OLLAMA_MAX_CONCURRENT=1, queue wait 900s, busy error BN/EN
- keep_alive=30m + background warmup preload
- num_ctx=4096, num_predict=512 (env configurable)
- Context trim: last 6 turns + relevant memory, 6000 char cap; prompt caps
- No retry on timeout (duplicate generation); malformed stream lines skipped, all-malformed = typed error
- Streaming timeout exception classification fixed (ConnectionError wrapping ReadTimeout)
- Status cache 5s; model validated against installed list
