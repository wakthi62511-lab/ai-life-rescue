"""Freefall-like free voice chat in AI Life Rescue Chat (2026-12-16).

Browser Web Speech API only: no key, no paid service, no backend change.
Hands-free loop: tap mic -> live transcript -> silence auto-send ->
reply read aloud in its own language -> listen again; tap to interrupt.
"""
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS = (ROOT / "frontend" / "app.js").read_text()
CSS = (ROOT / "frontend" / "app.css").read_text()


def test_voice_panel_ui_present():
    for marker in [
        'id=voicePanel', 'id=voiceOrb', 'id=voiceStatus', 'id=voiceLive',
        'id=voiceLangSel', 'id=voiceReplySel', 'id=voiceRateSel',
        'value="bn-BD"', 'value="hi-IN"', 'value="ur-PK"', 'value="en-US"',
        'data-act="voiceChat"', 'data-act="voiceIn"',
        'data-act="voiceOut"', 'data-act="voiceStop"',
        "Ctrl+Shift+V", "mic runs only after your tap",
    ]:
        assert marker in JS, marker
    assert ".voicePanel" in CSS and ".voiceOrb" in CSS
    assert '@keyframes voicePulse' in CSS


def test_hands_free_loop_wiring():
    # live interim transcript + continuous recognition + silence auto-send
    assert "r.interimResults=true" in JS
    assert "r.continuous=!!handsFree" in JS
    assert "voiceArmSilence" in JS and "1600" in JS
    # reply hook speaks then re-listens; errors re-listen instead of dying
    assert "voiceOnReply(d.reply)" in JS
    assert "voiceOnChatError()" in JS
    # interrupt + stop paths
    assert "tap mic to interrupt" in JS
    assert "function voiceStopAll()" in JS
    assert 'if(p!=="Chat")voiceStopAll()' in JS  # leaving Chat stops mic
    assert "voiceChat,voiceStop,sendFeedback" in JS  # actions registered
    # honest unsupported-browser message, typing always works
    assert "use Chrome/Edge. Typing works." in JS
    # mic permission failure is explained, not silent
    assert "Mic blocked — allow microphone permission" in JS


def test_no_paid_or_keyed_voice_service():
    for bad in ["api.openai.com", "elevenlabs", "deepgram", "assemblyai",
                "speech.googleapis", "VOICE_API_KEY"]:
        assert bad not in JS.lower() if bad.islower() else bad not in JS


def test_voice_core_helpers_in_node():
    node = shutil.which("node")
    assert node, "node required for voice core test"
    core = JS.split("/*VOICE-CORE-START*/")[1].split("/*VOICE-CORE-END*/")[0]
    script = core + """
const out = {
  bn: detectSpeechLang("তুমি কেমন আছো?"),
  hi: detectSpeechLang("नमस्ते, आप कैसे हैं?"),
  ur: detectSpeechLang("السلام علیکم، آپ کیسے ہیں؟"),
  en: detectSpeechLang("Hello, how are you?"),
  wake: stripWakePhrase("Hey Rescue, open my tasks"),
  wakeBn: stripWakePhrase("তুমি কেমন আছো"),
  clean: cleanSpeechText("**Bold** [link](https://x.com) `code`"),
  chunks: chunkSpeech("One. Two? " + "word ".repeat(80) + "End।", 120),
};
console.log(JSON.stringify(out));
"""
    r = subprocess.run([node, "-e", script], capture_output=True, text=True,
                       timeout=30)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    assert out["bn"] == "bn-BD"
    assert out["hi"] == "hi-IN"
    assert out["ur"] == "ur-PK"
    assert out["en"] == "en-US"
    assert out["wake"] == "open my tasks"
    assert out["wakeBn"] == "তুমি কেমন আছো"
    assert "https://" not in out["clean"] and "*" not in out["clean"]
    assert len(out["chunks"]) >= 3
    assert all(len(c) <= 130 for c in out["chunks"])
