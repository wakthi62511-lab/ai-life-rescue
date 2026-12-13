# V9 Windows Test Guide (owner PC)
1. Download ai-life-rescue-FIXED-v9.zip, Expand-Archive over Downloads\ai-life-rescue-FIXED-v2 -Force
2. Restart app, Ctrl+F5, v9 badge check
3. Chat "Who are you?" exact identity; model selector qwen3.5:4b/llama3.2:3b switch test
4. Agents page multi-agent goal; Automation workflow create/run; System health
5. validate_windows.py --quick → 20/20 expected
6. Scheduled workflows: call POST /api/v9/workflows/run-due (logged in) or Task Scheduler curl — no daemon
