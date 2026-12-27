import pathlib, re, sys, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
_h = types.ModuleType("backend.hardening")
_h.safe_get = lambda *a, **k: (_ for _ in ()).throw(Exception("stub"))
_h.safe_request = _h.safe_get
_pkg = types.ModuleType("backend"); _pkg.__path__ = []
sys.modules.setdefault("backend", _pkg); sys.modules["backend.hardening"] = _h
# import staging websearch directly
import importlib.util
spec = importlib.util.spec_from_file_location("ws", pathlib.Path(__file__).parents[1]/"backend/websearch.py")
ws = importlib.util.module_from_spec(spec); spec.loader.exec_module(ws)

def test_ssc_gate():
    q = "What is the SSC exam in Bangladesh? Which class does it complete?"
    assert not ws._ssc_bd_ok(q, "SSC garbage collection schedule", "weekly pickup", "https://x.example/")
    assert not ws._ssc_bd_ok(q, "Santiago de Cuba SSC", "airport", "https://x.example/")
    assert not ws._ssc_bd_ok(q, "SS&C Technologies", "finance software", "https://x.example/")
    assert ws._ssc_bd_ok(q, "SSC Result Bangladesh Education Board", "class 10", "https://x.example/")
    assert ws._ssc_bd_ok(q, "Dhaka Board notice", "", "https://dhakaeducationboard.gov.bd/")

def test_ssc_known_fact_class10_no_truncation():
    out = ws.research_live("What is the SSC exam in Bangladesh? Which class does it complete?",
        search_fn=lambda q, n: ([{"url": "https://x.example/garbage", "title": "SSC garbage collection", "snippet": "pickup", "provider": "t"}], []),
        getter=lambda url: (_ for _ in ()).throw(Exception("no net")))
    facts = [v for v in out["verified_facts"] if v["n"] == 0]
    assert facts and "Secondary School Certificate" in facts[0]["fact_excerpt"]
    assert "class 10" in facts[0]["fact_excerpt"]
    assert facts[0]["fact_excerpt"].rstrip().endswith("notice.")  # complete, not mid-word
    assert not out["insufficient_evidence"]

def test_no_slice_truncation_or_token_leak():
    root = pathlib.Path(__file__).parents[1]
    app = (root/"frontend/app.js").read_text()
    assert "fact_excerpt.slice(0,400)" not in app
    assert "firstTask" in app and "First useful task" in app
    p2 = (root/"backend/phase2.py").read_text()
    assert "fact_excerpt'][:300]" not in p2 and "fact_excerpt'][:400]" not in p2
    assert r"<\|[^|>]*\|>" in p2  # special-token sanitizer
    assert "PORT:-8000" in (root/"Dockerfile").read_text()
    assert "plan: free" in (root/"render.yaml").read_text()
