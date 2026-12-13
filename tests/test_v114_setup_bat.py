"""v11.4 regression: owner-PC '. was unexpected at this time' (2026-12-13).

Root cause: setup-and-run.bat v11.3 had an unescaped closing parenthesis
inside a parenthesized block:
    > "requirements.txt" echo # Pinned 2026-12-12 (P0). Recreated ...
cmd.exe ended the block at that ')', then tried to run the remainder
'. Recreated ...' as a command. The .bat files also had LF-only line
endings, which breaks cmd.exe labels/blocks on some Windows builds.

Fix: launchers rewritten goto-style with NO parenthesized blocks and
CRLF line endings. These tests assert that class of bug cannot return.
Windows execution itself is NOT VERIFIED in this Linux VM.
"""
import re
from pathlib import Path

from fastapi.testclient import TestClient

from backend.main import app

ROOT = Path(__file__).resolve().parent.parent
LAUNCHERS = ["setup-and-run.bat", "run.bat", "uninstall.bat"]


def _lines(name):
    return (ROOT / name).read_bytes().decode("ascii").splitlines()


def test_all_bat_files_use_crlf():
    for p in sorted(ROOT.glob("*.bat")):
        data = p.read_bytes()
        assert data.count(b"\n") == data.count(b"\r\n"), f"{p.name} has LF-only lines"
        assert data.endswith(b"\r\n"), f"{p.name} must end with CRLF"


def test_launchers_have_no_parenthesized_blocks():
    for name in LAUNCHERS:
        for i, line in enumerate(_lines(name), 1):
            s = line.strip()
            assert not s.startswith(")"), f"{name}:{i} block-close line: {s}"
            # A block opens with 'if ... (' / ') else (' at end of line.
            assert not re.search(r"\bif\b.*\($", s), f"{name}:{i} block-open: {s}"
            assert "else (" not in s, f"{name}:{i} else-block: {s}"


def test_setup_bat_has_no_unescaped_paren_echo():
    s = (ROOT / "setup-and-run.bat").read_text()
    assert "(P0)" not in s  # exact v11.3 killer line
    for i, line in enumerate(_lines("setup-and-run.bat"), 1):
        stripped = line.strip().lower()
        if stripped.startswith("echo") and not stripped.startswith("echo("):
            # echo text must not contain parentheses at all in setup
            assert "(" not in line and ")" not in line, f"setup:{i} {line}"


def test_every_goto_target_label_exists():
    for name in LAUNCHERS:
        lines = _lines(name)
        labels = {l.strip()[1:].lower() for l in lines if l.strip().startswith(":")}
        for line in lines:
            for target in re.findall(r"\bgoto\s+:([A-Za-z0-9_]+)", line, re.I):
                assert target.lower() in labels, f"{name}: goto :{target} has no label"


def test_v114_badge_and_health():
    c = TestClient(app)
    d = c.get("/api/health").json()
    assert d["version"] == "12.6.0"
    assert ">v12.6.0<" in (ROOT / "frontend/index.html").read_text()
    for name in LAUNCHERS:
        assert "v12.6.0" in (ROOT / name).read_text(), name
