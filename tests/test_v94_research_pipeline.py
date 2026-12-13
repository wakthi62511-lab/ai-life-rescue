from backend.websearch import extract_urls, research_live

PAGE="<html><head><title>GPT-4</title></head><body><p>"+"GPT-4 is a large multimodal model accepting image and text inputs and producing text outputs with human-level performance on benchmarks. "*3+"</p></body></html>"
class R:
    status_code=200; text=PAGE; headers={}
def getter(url,timeout=15,headers=None): return R()
def no_search(q,n): raise AssertionError("search must not run for direct URL")

def test_extract_urls():
    assert extract_urls("fetch https://openai.com/index/gpt-4/.") == ["https://openai.com/index/gpt-4/"]
def test_direct_url_fetched_not_searched():
    o=research_live("fetch https://openai.com/index/gpt-4/",5,search_fn=no_search,getter=getter)
    assert o["live"] and o["fetched_pages_count"]==1 and not o["insufficient_evidence"]
    assert o["citations"][0]["fetch_ok"] and o["citations"][0]["title"]=="GPT-4"
    assert o["provider"]=="Direct URL (user-supplied)"
def test_direct_fetch_failure_kept_not_labelled_fetched():
    def bad(url,timeout=15,headers=None): raise ConnectionError("boom")
    o=research_live("https://example.com/x",5,search_fn=no_search,getter=bad)
    assert o["fetched_pages_count"]==0 and o["insufficient_evidence"]
    assert len(o["citations"])==1 and not o["citations"][0]["fetch_ok"]
    assert o["rejected_sources"] and "boom" in o["rejected_sources"][0]["reason"]
def test_search_results_kept_when_fetch_fails():
    def search(q,n): return ([{"url":"https://a.example/1","title":"Alpha topic","snippet":"s","provider":"Bing RSS"}],[])
    def bad(url,timeout=15,headers=None): raise ConnectionError("down")
    o=research_live("alpha topic research",5,search_fn=search,getter=bad)
    assert o["search_results_count"]==1 and len(o["citations"])==1
    assert not o["citations"][0]["fetch_ok"] and o["fetched_pages_count"]==0
