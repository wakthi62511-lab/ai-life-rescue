# Research Agent Audit (v9.5, 2026-12-12)
Root cause: OpenAI page has no article:published_time/datePublished metadata; visible date "March 14, 2023" is an unlabeled standalone paragraph, extractor only accepted metadata or Published/Posted-labelled dates, and excerpt was first 1400 chars. Model therefore never received the date and claimed source lacked it.
Pipeline: request -> direct URL/search -> SSRF fetch -> extract_page -> relevance/QC -> verified_facts -> analysis prompt (excerpt 500 chars) -> answer. Context truncation also risked losing stats/feedback passages.
