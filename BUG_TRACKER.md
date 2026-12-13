# Bug Tracker — Phase 4 functional (12 Dec 2026)
Independent backup before fixes: ~/workspace/ai-life-rescue-backup-functional-20261211-205816.zip (unzip -t OK).
| ID | Pri | Bug | Status |
|---|---|---|---|
|F-01|P3|After login/register, header username + Logout stayed hidden until reload (doAuth didn't refresh identity)|FIXED — await showAuth() after auth; regression test|
|F-02|P3|Theme choice not persisted; language button label wrong on reload with BN stored|FIXED — localStorage theme + init labels/lang; regression test|
|F-03|P3|Emergency page showed Save-contact form to visitors; saving only failed with login alert|FIXED — form only when authenticated, login hint otherwise; 999 stays public; regression test|
|F-04|P2|AI chat has no configured provider in test env — replies are honest fallback, not real AI|NOT A CODE BUG — requires Ollama or Ember key on owner PC; documented, not faked|
|F-05|P2|Bangla UI translates nav labels only; page body mostly English|OPEN — full i18n is a product improvement, not safe quick fix|
|F-06|P3|Header status shows Ollama only, not Ember provider state (Models page shows it)|OPEN minor|
|F-07|P3|16 nav items wrap to multiple rows on mobile (usable, no overflow/pageerrors)|OPEN cosmetic|
No P0/P1 bugs found. Initial E2E failures (13) were tester payload errors, corrected and re-run 136/136 — not product bugs.
