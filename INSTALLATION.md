# Installation

Requirements: Python 3.11+ (owner verified 3.13.17), optional Ollama.
Deps pinned in requirements.txt (fastapi, uvicorn, requests,
python-multipart, fpdf2, pypdf, playwright, Pillow).

Windows: extract zip -> setup-and-run.bat -> http://127.0.0.1:8000
Manual: python -m venv .venv; .venv\Scripts\python -m pip install -r requirements.txt;
.venv\Scripts\python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
Linux/macOS: ./run.sh
Playwright browser (optional): python -m playwright install chromium
Update: extract new zip over the same folder (zip contains no DB/.venv),
restart app, hard-refresh browser. Badge in logo shows version.
