# v7.1 Bug Tracker
| # | Bug | Severity | Status |
|---|---|---|---|
| 1 | Browser extract offline → unhandled 500 | High | FIXED structured unavailable |
| 2 | Deep research offline exception missing `summary` | High | FIXED |
| 3 | Rescue fetch failure lacked text/verification fields | Medium | FIXED |
| 4 | Recovery agent never assigned by planner | Medium | FIXED rule added |
| 5 | Unknown swarm agent silently accepted | Medium | FIXED 400 |
| 6 | conftest reused ALR_DB → sqlite/auth pollution flakes | Medium | FIXED fresh DB/session |
| 7 | Network-dependent tests assumed example.com reachable | Medium | FIXED honest-offline assertions |
| 8 | Studio PIL art not diffusion; slideshow MP4 | Known limit | Labelled, needs SD/paid |
| 9 | Scheduler reminder-only; email/social/MCP need credentials | Known limit | Partial, documented |
| 10 | llama3.2:3b Bangla quality weak | Model limit | Try qwen3.5:4b; Ember key owner step |
| 11 | No HTTPS/MFA/external pen test | Deploy blocker | Public deploy NOT ready |

## v7.2
- FIXED (test isolation): browser-extract offline test required real DNS
  via validate_public_url; mocked validation there, added mocked-DNS
  failure/private/mixed/public tests. Also isolated 2 older phase2
  network-dependent tests. Full suite 161/161 twice, offline-simulated
  targeted 30/30. No SSRF weakening, no app logic change.
