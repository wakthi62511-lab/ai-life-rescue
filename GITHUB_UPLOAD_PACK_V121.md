# GitHub upload pack — v12.1 open registration (2026-12-13)

Upload/replace these files in wakthi62511-lab/ai-life-rescue (main), commit, Railway auto-deploys from GitHub. No new env vars needed (ALR_PUBLIC_REGISTRATION defaults on; set 0 only to restore invite-only). Keep existing Railway vars ALR_HOST=0.0.0.0 and ALR_ALLOWED_HOSTS. Verify after deploy: badge v12.1, login screen shows 'Create free account', register a test user, check plan early_access, admin vendaje still logs in.

## Changed/new files vs v12.0 zip (34)

- CHANGELOG.md
- README.md
- backend/p0.py
- backend/v120.py
- backend/version.py
- frontend/app.js
- frontend/index.html
- installer/ai-life-rescue.iss
- run.bat
- setup-and-run.bat
- tests/test_deployment_gate.py
- tests/test_hardening.py
- tests/test_p0.py
- tests/test_v101_research_generic.py
- tests/test_v102_final_qa.py
- tests/test_v103_security_trust.py
- tests/test_v10_ultimate.py
- tests/test_v111_final_audit.py
- tests/test_v112_deployment.py
- tests/test_v113_installer.py
- tests/test_v114_setup_bat.py
- tests/test_v115_account_recovery.py
- tests/test_v115_free_tools.py
- tests/test_v116_global_search.py
- tests/test_v117_everyday_tools.py
- tests/test_v118_final_tools.py
- tests/test_v119_tunnel_host.py
- tests/test_v11_chat_platform.py
- tests/test_v120_saas.py
- tests/test_v121_open_registration.py
- tests/test_v92_research.py
- tests/test_v96_research_reliability.py
- tests/test_v9_ultimate.py
- uninstall.bat

Full flat zip: ~/workspace/your_files/ai-life-rescue-FIXED-v12.1.zip (329 files, no DB/.venv/secrets). Tests: 345 passed.
