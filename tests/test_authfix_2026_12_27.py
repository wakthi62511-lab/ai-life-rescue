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
def test_danger_en_preserved_banglish_medical_broad():
 h=(ROOT/"backend/hardening.py").read_text()
 for term in ["someone is attacking","house is on fire","can't breathe","chest pain",
   "bleeding heavily","overdose","shash nite parchi na","buke betha","rokto porche",
   "agun legeche","bish kheyechi","DANGER_BANGLISH"]:
  assert term in h, term
 assert "] + DANGER_BANGLISH" in h
 # Broad detection: compact (no-space) matching for danger too.
 assert 'for k in DANGER_EN + DANGER_BN)' in h and 'compact' in h
def test_banglish_medical_danger_functional():
 import importlib.util, sys
 repo=ROOT.parent  # ai-life-rescue/ (backend.p0 lives there pre-deploy)
 if str(repo) not in sys.path: sys.path.insert(0,str(repo))
 spec=importlib.util.spec_from_file_location("authfix_hardening",ROOT/"backend/hardening.py")
 mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
 for text in ["amar shash nite parchi na","buke betha hocche","rokto porche onek",
   "bashay agun legeche","bish kheyechi","bukebetha","I have chest pain",
   "someone is attacking me","house is on fire"]:
  hit=mod.detect_crisis(text); assert hit and hit["kind"]=="immediate_danger", text
 hit=mod.detect_crisis("amar buke betha")
 assert hit["language"]=="bn" and hit["input_language"]=="banglish" and hit["message_banglish"]
 assert mod.detect_crisis("help me write a poem") is None
 assert "chest pain" in mod.DANGER_EN and "buke betha" in mod.DANGER_EN
def test_forgot_click_visible_view():
 s=(ROOT/"frontend/app.js").read_text()
 # Click must visibly switch view, not only write small <pre> text.
 assert 'data-act="showForgot"' in s and "function showForgot()" in s
 assert "🔑 Forgot password" in s and 'id=fid' in s and "Send reset link" in s
 assert 'data-act="forgotPw">Forgot password?' not in s
 assert "showAuth,showForgot,forgotPw" in s  # registered in ACTIONS
 assert "⏳ Sending reset link" in s and 'role="status"' in s
def test_banglish_chest_pain_medical_card_not_mental():
 import importlib.util, sys
 repo=ROOT.parent
 if str(repo) not in sys.path: sys.path.insert(0,str(repo))
 spec=importlib.util.spec_from_file_location("authfix_hardening2",ROOT/"backend/hardening.py")
 mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
 for text in ["amar buke betha hocche","shash nite parchi na","rokto porche",
   "I have chest pain","আমার বুকে ব্যথা"]:
  hit=mod.detect_crisis(text)
  assert hit["kind"]=="immediate_danger" and hit["card_type"]=="medical_emergency", text
  for f in ["message_bn","message_en","message_banglish"]:
   assert "999" in hit[f] and "Kaan Pete Roi" not in hit[f] and "কান পেতে রই" not in hit[f], (text,f)
   assert "একা নন" not in hit[f] and "You are not alone" not in hit[f] and "eka na" not in hit[f], (text,f)
 hit=mod.detect_crisis("amar buke betha")
 assert hit["input_language"]=="banglish" and "Medical emergency" in hit["message_banglish"]
 assert "hospital" in hit["message_banglish"]
 # Self-harm keeps mental-crisis card with talk line.
 hit=mod.detect_crisis("ami morte chai")
 assert hit["kind"]=="self_harm" and hit["card_type"]=="mental_crisis"
 assert "Kaan Pete Roi" in hit["message_banglish"] and "কান পেতে রই" in hit["message_bn"]
