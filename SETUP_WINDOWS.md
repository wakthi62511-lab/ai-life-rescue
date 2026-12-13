> **2026-12-12 update:** use **RUN-VALIDATION.bat** (double-click) for validation; setup recreates requirements.txt if missing; zip is flat. See WINDOWS_SETUP_GUIDE.md + OWNER_WINDOWS_VALIDATION.md.

# AI Life Rescue — Windows One-Click Setup / উইন্ডোজ সেটআপ

> **Status: script logic inspected, NOT tested on Windows** (built in Linux VM — Wakthi's PC-তে প্রথম run-ই আসল test).

## এক ক্লিকে চালু / One click

1. `ai-life-rescue.zip` download করে unzip করুন (যেমন `C:\Users\<আপনি>\ai-life-rescue`).
2. Folder-এর ভিতরে **`setup-and-run.bat`** double-click করুন।
3. Browser নিজে খুলবে: **http://127.0.0.1:8000** — প্রথম account-ই admin হবে।

## Script যা করে / What the script does

| Step | কাজ |
|---|---|
| 1 | Python check (`py -3` / `python`) — না থাকলে python.org link + "Add to PATH" নির্দেশ, pause |
| 2 | `.venv` তৈরি (আগে থাকলে reuse) |
| 3 | Pinned `requirements.txt` install (FastAPI, uvicorn, fpdf2, pypdf, Pillow, Playwright…) |
| 4 | Ollama check: `curl http://127.0.0.1:11434/api/tags` |
| 5 | Ollama না চললে: official **https://ollama.com/download** দেখায়, জিজ্ঞেস করে fallback mode-এ চালাবেন কিনা |
| 6 | `llama3.2:3b` model check — না থাকলে **Y/N জিজ্ঞেস করে** (~2 GB download), Y দিলেই `ollama pull llama3.2:3b` |
| 7 | আগের `ai_life_rescue.db` থাকলে timestamped backup: `backups\ai_life_rescue-backup-YYYYMMDD-HHMMSS.db` |
| 8 | App start `127.0.0.1:8000` (শুধু এই PC, public না) + 4 সেকেন্ড পর browser open |

Admin rights লাগে না। Port 8000/11434 internet-এ খোলা হয় না।

## আগে থেকে লাগবে / Prerequisites

- **Python 3.11+** — https://www.python.org/downloads/ ("Add python.exe to PATH" tick দিন)
- **Ollama** (real AI-এর জন্য, free) — https://ollama.com/download
- Internet শুধু প্রথমবার: package install + model download (~2 GB)। তারপর local AI offline চলবে।

## সমস্যা হলে / Troubleshooting

- **"Python not found"** → Python install করে "Add to PATH" দিয়ে PC restart, আবার `setup-and-run.bat`।
- **"Ollama is not running"** → Ollama app খুলুন (system tray-তে চলবে), তারপর আবার script চালান। Ollama ছাড়া app চলবে কিন্তু reply হবে honest fallback, real AI না।
- **Model download fail** → internet/disk check (কমপক্ষে 3 GB free), পরে CMD-তে: `ollama pull llama3.2:3b`
- **Port 8000 busy** → আগের app window বন্ধ করুন (Ctrl+C), তারপর আবার চালান।
- **SmartScreen warning** → "More info" → "Run anyway" (নিজের project file বলে)।
- App বন্ধ করতে: script window-তে **Ctrl+C**।

## যাচাই / Verify real AI

App খুললে **Models** page-এ Ollama **WORKING** + `llama3.2:3b` দেখালে real local AI চালু। Chat-এ বাংলায় প্রশ্ন করে দেখুন।

## নিরাপত্তা / Safety

- App শুধু `127.0.0.1`-এ bind — বাইরে থেকে কেউ ঢুকতে পারবে না।
- Ollama-ও localhost-এই রাখুন, port-forward করবেন না।
- DB backup প্রতিবার start-এর আগে `backups\` folder-এ জমে; পুরনোগুলো মাঝে মাঝে মুছে ফেলতে পারেন।
