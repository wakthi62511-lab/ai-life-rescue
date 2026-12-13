# Dependency Audit — v10.3
[FACT] requirements.txt pinned exact versions (fastapi, uvicorn, requests, python-multipart, fpdf2, pypdf, playwright, Pillow). pip-audit -r requirements.txt 2026-12-12: No known vulnerabilities found.
Update procedure: bump one pin at a time → pip-audit → full pytest → owner Windows smoke test → changelog. Never auto-upgrade blindly.
[UNKNOWN] Transitive pins are not fully locked (no lockfile with hashes); add pip-tools/uv lock + hashes before commercial distribution. Playwright browsers are not bundled; browser agent needs separate install — disclose.
Licenses: see SBOM.md; fpdf2 LGPL-3.0-only and certifi MPL-2.0 need distribution compliance review; model licenses (llama3.2/qwen) are the model providers' terms — do not bundle models without checking.
