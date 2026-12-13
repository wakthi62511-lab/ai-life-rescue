# Research Accuracy Fixes (v9.5)
- extract_page: author, published vs updated dates, headings, up to 60 paragraphs, statistics sentences, blockquotes; standalone visible date only when a whole early paragraph is exactly a date (prevents title/body boundary false dates).
- relevant_passages(): query-scored passage retrieval (stats boosted) used in verified_facts and analysis context (2000 chars/source).
- verify_claims(): dates/percentages/URLs in generated analysis checked against fetched corpus; unsupported flagged in response, never silently relied on.
- Deep research report object: question, executive summary, key findings, dates/statistics, source references, evidence passages, information not found, limitations, verification.
- Absence in extracted passages is documented as not proof source lacks information.
