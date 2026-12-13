# RESEARCH DIAGNOSTIC — v10 acceptance A–E (live, 2026-12-12, Linux VM)

## Root cause history (fixed in v9.2–v9.6, re-verified in v10)
Research originally answered from model knowledge / DDG-only snippets;
URL-in-request was searched as keywords; visible dates were missed.
Fixes live in backend/websearch.py: free providers (SearXNG if
SEARXNG_URL set → Bing RSS → DuckDuckGo Lite → DuckDuckGo HTML),
SSRF-guarded per-source fetch, canonical-URL/title dedupe, facts only
from fetched pages, metadata/visible dates only (never search/crawl
date), relevance + duplicate-content rejection with reasons, exact
provider label, <3 valid = insufficient evidence, direct-URL fetch,
deterministic claim verification (labelled NOT semantic).

## Providers independently (query "OpenAI official website")
- Bing RSS: 5 results (openai.com, /auth/login/, /news/ …)
- DuckDuckGo Lite: 5 results. DuckDuckGo HTML: 5 results.
- SearXNG: not configured (no SEARXNG_URL) — not claimed.

## A. Search official OpenAI website
Provider Bing RSS, 6 results, 6 unique, 1 fetched+relevant
(help.openai.com), insufficient_evidence=true honestly reported;
openai.com pages fetched but rejected (no substantial readable text /
irrelevant) with reasons — never counted as fetched sources.

## B. Direct fetch https://openai.com/index/gpt-4/
Provider "Direct URL (user-supplied)", fetched 1, title GPT-4,
published_date 2023-03-14 (visible page date), statistics extracted:
82% less likely disallowed content, 40% more likely factual vs
GPT-3.5 internal evaluations, over 50 experts early feedback.

## C/D. Current AI announcements + dates (live)
- "AI news December 12 2026": Bing RSS, 8 results, 8 unique,
  5 fetched; page dates where stated (explainx.ai 2026-12-12,
  humai.blog 2026-12-03), others null "date not stated".
- "OpenAI announcement December 2026": 5 fetched, dates 2026-12-04
  to 2026-12-12 from pages. Generic query "AI announcement December
  2026" returned homepages, 0 fetched, insufficient evidence —
  query specificity matters, reported honestly, nothing invented.

## E. Offline simulation
Providers forced to raise ConnectionError → live=false, provider null,
fetched 0, citations 0, error "Search returned no sources (offline,
blocked, or no matches)." No fabricated sources/dates.

## Remaining limitations
JS-rendered/bot-blocked pages may reject (403/no readable text);
search quality depends on free providers + query specificity;
verification is deterministic evidence matching, not semantic proof;
owner-PC v10 research check pending install.

## v10.2 A-F live 2026-12-12
Providers Bing/DDG Lite/DDG HTML each 5 for OpenAI query; SearXNG not configured. A after fix 5 fetched openai domains; B GPT-4 2023-03-14; C 5 fetched dated 2026-12-12/08; D dedupe 19 unique 5 fetched; E dates page-only; F offline live:false 0 citations.
