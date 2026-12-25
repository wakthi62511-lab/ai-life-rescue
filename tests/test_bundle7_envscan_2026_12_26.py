"""Bundle7 tests: TinyFish env-scan + diagnostic names + dashboard jargon.

Run: python3 tests/test_bundle7_envscan_2026_12_26.py
(pytest-compatible too; no pytest fixtures used.)
"""
import contextlib
import importlib.util
import os
import sys
import types
from pathlib import Path

STAGE = Path(__file__).resolve().parents[1]
_pkg = types.ModuleType("backend"); _pkg.__path__ = []
sys.modules.setdefault("backend", _pkg)
_hard = types.ModuleType("backend.hardening")
_hard.safe_get = lambda *a, **k: None
_hard.safe_request = lambda *a, **k: None
sys.modules.setdefault("backend.hardening", _hard)


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


ws = _load("bundle7_websearch", STAGE / "backend" / "websearch.py")
APP = (STAGE / "frontend" / "app.js").read_text(encoding="utf-8")
SRC = (STAGE / "backend" / "websearch.py").read_text(encoding="utf-8")


@contextlib.contextmanager
def env(**pairs):
    """Set exactly these tiny/fish env vars; restore afterwards."""
    saved = {k: v for k, v in os.environ.items()
             if "tiny" in ws._env_name_normalized(k)
             or "fish" in ws._env_name_normalized(k)}
    for k in list(saved):
        del os.environ[k]
    os.environ.update(pairs)
    try:
        yield
    finally:
        for k in list(os.environ):
            n = ws._env_name_normalized(k)
            if "tiny" in n or "fish" in n:
                del os.environ[k]
        os.environ.update(saved)


# --- exact + variant names -------------------------------------------
def test_exact_canonical_and_misname():
    with env(TINYFISH_API_KEY="  k1  "):
        assert ws._tinyfish_key() == "k1"
    with env(**{"Tiny Fish Ai": "k2"}):
        assert ws._tinyfish_key() == "k2"


def test_name_variants_scan():
    for name in ["tiny fish ai", "TINY-FISH-AI", "TinyFishAi",
                 " tiny_fish_ai ", "Tiny\u200bFish\u200bAi",
                 "TinyFish API Key", "tinyfish", "TINYFISH",
                 "My TinyFish Key", "FISH_TINY_TOKEN",
                 "tiny.fish.key.v2"]:
        with env(**{name: "scan-key"}):
            assert ws._tinyfish_key() == "scan-key", name


def test_canonical_priority_over_scan():
    with env(**{"My TinyFish Key": "scan", "Tiny Fish Ai": "misname",
                "TINYFISH_API_KEY": "canonical"}):
        assert ws._tinyfish_key() == "canonical"


def test_normalized_set_beats_contains_both():
    with env(**{"My TinyFish Key": "contains", "tiny-fish-ai": "known"}):
        assert ws._tinyfish_key() == "known"


def test_empty_values_ignored():
    with env(**{"TINYFISH_API_KEY": "   ", "Tiny Fish Ai": "",
                "tinyfishai": "real"}):
        assert ws._tinyfish_key() == "real"
    with env(**{"Tiny Fish Ai": "  "}):
        assert ws._tinyfish_key() == ""


def test_unrelated_names_do_not_match():
    with env(TINY="x", FISH_KEY="y", FISHING="z", TINYURL="w"):
        assert ws._tinyfish_key() == ""


# --- diagnostic names: names only, capped ----------------------------
def test_env_names_present_names_only():
    with env(**{"Tiny Fish Ai": "SECRET-VALUE-123", "OTHER": "v",
                "FISH_KEY": "also-secret"}):
        names = ws._tinyfish_env_names_present()
        assert "Tiny Fish Ai" in names and "FISH_KEY" in names
        assert "OTHER" not in names
        assert "SECRET-VALUE-123" not in repr(names)
        assert "also-secret" not in repr(names)


def test_env_names_present_empty_and_capped():
    with env():
        assert ws._tinyfish_env_names_present() == []
    many = {f"TINYFISH_{i}": "v" for i in range(12)}
    many["TINY" + "X" * 100] = "v"
    with env(**many):
        names = ws._tinyfish_env_names_present()
        assert len(names) <= 8
        assert all(len(n) <= 64 for n in names)


def test_diagnostic_field_and_render_wired():
    assert '"tinyfish_env_names_present": _tinyfish_env_names_present()' in SRC
    assert APP.count("env names:") == 2
    assert "tinyfish_env_names_present" in APP


# --- dashboard provider jargon gone ----------------------------------
def test_no_provider_model_jargon_dashboard():
    assert "provider.provider" not in APP
    assert "provider.model" not in APP
    assert "kilo" not in APP.lower()
    assert "Cloud AI:" not in APP
    assert APP.count("AI ready — Banglay likhun") >= 3
    assert "AI ekhon busy" in APP


if __name__ == "__main__":
    fns = [(n, f) for n, f in sorted(globals().items())
           if n.startswith("test_") and callable(f)]
    failed = 0
    for name, fn in fns:
        try:
            fn(); print(f"PASS {name}")
        except Exception as e:  # noqa: BLE001
            failed += 1; print(f"FAIL {name}: {e!r}")
    print(f"{len(fns) - failed}/{len(fns)} passed")
    sys.exit(1 if failed else 0)
