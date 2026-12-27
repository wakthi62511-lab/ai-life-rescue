import pathlib
ROOT=pathlib.Path(__file__).resolve().parent.parent
def test_login_link_not_loop():
 s=(ROOT/"frontend/app.js").read_text(); assert 'data-act="showAuth" data-arg="login"' in s and 'href="/">Already have' not in s
def test_forgot_ui_and_endpoint():
 s=(ROOT/"frontend/app.js").read_text(); h=(ROOT/"backend/hardening.py").read_text()
 assert "forgotPw" in s and "/api/auth/forgot-password" in s and "resetPw" in s
 assert '@router.post("/api/auth/forgot-password")' in h and "recent>=3" in h
