from backend.websearch import _relevant
def test_official_website_dictionary_page_irrelevant():
    ok,hits=_relevant("official OpenAI website","OFFICIAL Definition & Meaning | Dictionary.com","official website definition meaning synonyms")
    assert ok is False
def test_official_website_openai_page_relevant():
    ok,hits=_relevant("official OpenAI website","OpenAI","OpenAI research and deployment")
    assert ok is True and "openai" in hits
def test_badge_v102():
    assert ">v12.4.1<" in open("frontend/index.html",encoding="utf-8").read()
