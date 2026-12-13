# Customer Onboarding Plan — AI LIFE RESCUE
Date: 2026-12-12 · Product version at writing: v10.1 (10.1.0) · Status: STRATEGY ONLY — no code, license enforcement, payment, account creation, or selling implemented in this phase. Final QA was running in parallel; re-verify counts/verdict after QA.
Labels: **[FACT]** verified from project files/live tests or cited source · **[ASSUMPTION]** untested belief · **[RECOMMENDATION]** proposal needing owner approval · **[UNKNOWN]** must verify before launch.

## Journey [RECOMMENDATION]
Website → understand (honest requirements: Windows, RAM/GPU, Ollama model download size) → start trial (email) → download installer → install → onboarding wizard → model setup → first task → guidance → voluntary upgrade.
## Gaps today [FACT]
Zip+PowerShell/bat install, Python dependency, manual Ollama+model pull, no wizard, no first-task tour, docs owner-focused. Beginner cannot succeed unaided reliably [ASSUMPTION based on owner install friction 2026-12-12].
## Required before launch
Signed Windows installer (bundled Python runtime, no PowerShell), first-run wizard (account/trial, model choice by hardware, Ollama auto-detect/install guidance, test chat), sample tasks per persona (creator/freelancer/agency), in-app help+diagnostics export, uninstaller preserving/exporting data option, update checker, Bangla+English onboarding. Success metric: install→first successful research/chat <15 min on clean Windows 11 [ASSUMPTION target], tested with 5 non-technical beta users.
