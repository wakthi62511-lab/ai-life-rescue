# Windows Setup & Validation

1. Download new ai-life-rescue.zip, unzip (keep old DB: copy ai_life_rescue.db into new folder, or unzip over old folder).
2. Double-click setup-and-run.bat (sets OLLAMA_TIMEOUT=600 etc).
3. Verify: `ollama list` shows llama3.2:3b; browser http://127.0.0.1:8000 header green Ollama; Models page WORKING + config timeouts shown.
4. Test prompts: Hello introduce yourself / বাংলায় নিজের পরিচয় দাও / ami kivabe customer pabo? / Create a 7-day business plan (long — should stream, not 120s fail) / Remember favourite drink is green tea -> What is my favourite drink?
5. If slow: shorter question, close heavy apps, check Task Manager CPU; raise OLLAMA_TIMEOUT in setup-and-run.bat only if needed.
6. Screenshot Models page + one long Bangla reply with elapsed time for real benchmark.
