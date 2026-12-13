# OLLAMA STREAMING PERFORMANCE
Verified in code (`backend/ollama_client.py`): connect/read timeout read=600s (`OLLAMA_TIMEOUT`), stream idle=180s, single-flight `OLLAMA_MAX_CONCURRENT=1`, queue 900s, keep_alive 30m + warmup, num_ctx 4096, num_predict 512, context trim 6000 chars, no retry-on-timeout duplicate. Mock slow-stream tests pass in suite.
**Owner-PC timings PENDING**: validate script records first-token + total for direct short/long + app EN/BN/Banglish. RX580 likely CPU inference; GPU acceleration NOT claimed.
