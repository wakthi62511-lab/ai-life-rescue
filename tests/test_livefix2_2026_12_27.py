import re
from backend.orchestration import glossary_answer, detect_language
from backend.websearch import html_to_text_and_links, research_live

def test_one_line_all6():
    cases=[
     ("What is salinity? one short sentence","en"),
     ("লবণাক্ততা মানে কী? এক লাইনে","bn"),
     ("Salinity mane ki ek line e bolo","banglish"),
     ("salinity মানে কী mixed Bangla-English এক লাইনে","mixed-bn-en"),
     ("लवणता क्या है? एक वाक्य","hi"),
     ("نمکیات کیا ہے؟ ایک جملہ","ur"),
    ]
    for q,lang in cases:
        g=glossary_answer(q)
        assert g, q
        assert "\n" not in g[1], (q,g)
        assert len(re.split(r"(?<=[।.۔])\s+",g[1].strip()))==1,(q,g)
    mixed=glossary_answer(cases[3][0])[1]
    assert "Salinity" in mixed and re.search(r"[\u0980-\u09FF]",mixed)

def test_ssc_what_is_bangladesh():
    out=research_live("What is the SSC exam in Bangladesh?",
      search_fn=lambda q,n:([{"url":"https://example.com/ssc-india","title":"SSC Staff Selection Commission India","snippet":"SSC exam India"}],[]),
      getter=lambda url,**k: type("R",(),{"status_code":200,"text":"<title>x</title><p>SSC Staff Selection Commission India exam</p>"})())
    assert out["insufficient_evidence"] is False
    assert any("Secondary School Certificate" in v["fact_excerpt"] for v in out["verified_facts"])

def test_links_current_example_and_link_page():
    # example.com current HTML has no <a> (verified 27Dec) -> 0 is correct
    got=html_to_text_and_links("<title>Example Domain</title><p>hi</p><script src=/s.js></script>","https://example.com")
    assert got["links"]==[]
    got=html_to_text_and_links('<a href="https://iana.org/domains/example">Learn more</a>',"https://example.com")
    assert got["links"][0]["href"]=="https://iana.org/domains/example"
