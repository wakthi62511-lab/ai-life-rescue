import pathlib
ROOT=pathlib.Path(__file__).resolve().parent.parent
def test_login_link_not_loop():
 s=(ROOT/"frontend/app.js").read_text(); assert 'data-act="showAuth" data-arg="login"' in s and 'href="/">Already have' not in s
def test_forgot_ui_and_endpoint():
 s=(ROOT/"frontend/app.js").read_text(); h=(ROOT/"backend/hardening.py").read_text()
 assert "forgotPw" in s and "/api/auth/forgot-password" in s and "resetPw" in s
 assert '@router.post("/api/auth/forgot-password")' in h and "recent>=3" in h
def test_preserve_cloudonly_solve_frontend():
 s=(ROOT/"frontend/app.js").read_text()
 assert "Ollama" not in s and "Cloud AI only" in s and "First useful task" in s and "firstTask" in s
def test_banglish_crisis_bangla_fallback():
 h=(ROOT/"backend/hardening.py").read_text()
 assert '"input_language"' in h and "banglish" in h and "message_banglish" in h
 assert '"language": "bn" if (bn or banglish) else "en"' in h
 assert "morte chai" in h and "আত্মহত্যা" in h and "message_bn" in h
