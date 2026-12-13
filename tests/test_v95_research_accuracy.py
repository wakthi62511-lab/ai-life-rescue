from backend.websearch import extract_page, relevant_passages, verify_claims
HTML="""<html><head><title>GPT-4</title><meta name="author" content="OpenAI"></head><body>
<h1>GPT-4</h1><p>March 14, 2023</p>
<p>We spent 6 months making GPT-4 safer. GPT-4 is 82% less likely to respond to requests for disallowed content and 40% more likely to produce factual responses than GPT-3.5 on our internal evaluations.</p>
<p>Training with human feedback We incorporated more human feedback, including feedback submitted by ChatGPT users, to improve behavior. We also worked with over 50 experts for early feedback.</p>
<blockquote>Important quote here for testing purposes.</blockquote></body></html>"""
def test_visible_unlabeled_date_and_fields():
    i=extract_page(HTML,"https://openai.com/index/gpt-4/")
    assert i["published_date"]=="2023-03-14" and i["author"]=="OpenAI"
    assert any("82%" in s for s in i["statistics"]) and i["quotes"] and i["headings"]
def test_passages_and_claim_verification():
    i=extract_page(HTML); ps=relevant_passages("human feedback experts",i["paragraphs"])
    assert any("ChatGPT users" in p and "50 experts" in p for p in ps)
    c=[{"fetch_ok":True,"url":"https://openai.com/index/gpt-4/","excerpt":i["excerpt"],"published_date":i["published_date"]}]
    assert verify_claims("Published March 14, 2023, 82% and 40%.",c)["passed"]
    assert not verify_claims("Published January 1, 2020, 99%.",c)["passed"]
def test_no_date_not_invented():
    assert extract_page("<title>x</title><p>"+"word "*30+"</p>")["published_date"] is None
