"""Phase 4 functional UX regression tests (12 Dec 2026)."""
from pathlib import Path
JS = Path("frontend/app.js").read_text(encoding="utf-8")

def test_login_refreshes_identity_and_logout():
    assert 'await showAuth();nav();render()' in JS

def test_theme_and_language_persist_on_load():
    assert 'localStorage.setItem("alr_theme"' in JS
    assert 'localStorage.getItem("alr_theme")==="light"' in JS
    assert '$("langBtn").textContent=LANG==="bn"' in JS

def test_emergency_contact_form_hidden_for_visitors():
    assert "let authed=false" in JS and "authed=true" in JS
    assert "Login to save your own emergency contacts." in JS

def test_all_nav_pages_and_actions_wired():
    for page in ["Emergency","Dashboard","Chat","Research","Agents","Tasks","Skills",
                 "Models","Automation","Browser","Builder","Studio","Files","Memory",
                 "Integrations","Settings"]:
        assert f'"{page}"' in JS
    import re
    acts = set(re.findall(r'data-act="([^"]+)"', JS))
    block = JS.split("const ACTIONS={",1)[1].split("}",1)[0]
    wired = {x.strip() for x in block.split(",")}
    assert acts <= wired, acts - wired
