# V96 Research Improvements
- verify_claims_v96: percentages, dates, URLs, proper names, citation validity,
  per-sentence supported/partially_supported/unsupported with evidence source +
  overlap, latest/current outdated flag. Method labelled honestly in every result.
- detect_contradictions: candidate same-context differing-% contradictions.
- assess_source_quality: kind (official/organisation/reputable secondary/unknown),
  freshness, relevance, limitations; official sources NOT auto-trusted.
- Report: contradictions, source_quality, confidence_and_limitations added;
  duplicate verification block removed.
- Bangla/Banglish keyword map for relevance matching (not translation).
- Frontend: contradictions + confidence + deterministic-method note; badge v9.6.
- Security preserved: SSRF safe_get, untrusted-source isolation, auth untouched.
