# Research Regression Results (v9.5, 2026-12-12)
Live fetch https://openai.com/index/gpt-4/ (real, not mocked): published_date 2023-03-14; statistics include 82% less likely disallowed content, 40% more likely factual vs GPT-3.5 internal evaluations, over 50 experts early feedback; passages include human feedback incl. feedback submitted by ChatGPT users.
Automated: tests/test_v95_research_accuracy.py 3 passed; research suites v92+v93+v94+v95 23 passed. Full suite result in FINAL_TEST_REPORT.md.
Limitations: claim verification is deterministic date/number/URL checking, not semantic fact-checking; author null when page states none.
