"""Regression tests for owner Windows failures (2026-12-12):
1. validate ps1 path error when run from C:\\Users\\User
2. requirements.txt missing in partial extract -> setup died
3. app not running -> validator asked username (owner typed Y)
Static checks (no Windows in CI) + validator behaviour checks.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read(name):
    return (ROOT / name).read_bytes().decode("utf-8", "replace")


def pins():
    return [l.strip() for l in read("requirements.txt").splitlines()
            if l.strip() and not l.startswith("#")]


def test_run_validation_double_click_launcher():
    s = read("RUN-VALIDATION.bat")
    assert 'cd /d "%~dp0"' in s                      # self-locate, any cwd
    assert "validate_windows.py" in s
    assert r'"%CD%\validate-windows.ps1" -Quick' in s  # absolute path, quick
    assert ".venv\\Scripts\\python.exe" in s
    assert "llama3.2:3b" in s and "11434" in s and "8000" in s
    assert "uvicorn backend.main:app --host 127.0.0.1 --port 8000" in s  # safe start
    assert "pause" in s                              # readable errors stay visible


def test_setup_recreates_requirements_inline_with_same_pins():
    s = read("setup-and-run.bat")
    assert 'cd /d "%~dp0"' in s
    assert 'if exist "requirements.txt" goto :requirements_ok' in s  # v11.4 goto-style, no blocks
    for pin in pins():
        assert pin in s, f"setup inline requirements missing {pin}"
    assert "ai-life-rescue\\backend\\main.py" in s    # nested extract handling
    assert "/api/health" in s                        # already-running guard


def test_run_bat_recreates_requirements_and_quotes_cd():
    s = read("run.bat")
    assert 'cd /d "%~dp0"' in s
    for pin in pins():
        assert pin in s


def test_validate_ps1_absolute_paths_and_venv_python():
    s = read("validate-windows.ps1")
    assert "$PSScriptRoot" in s
    assert "Join-Path $ProjectDir \"validate_windows.py\"" in s
    assert ".venv\\Scripts\\python.exe" in s
    assert "param([switch]$Quick, [switch]$Benchmark)" in s
    assert "python validate_windows.py" not in s    # old relative bug


def test_find_and_validate_never_overwrites_existing():
    s = read("find-and-validate.ps1")
    assert "Expand-Archive" in s
    assert "-Force" not in s                         # old DB-overwrite risk
    assert "ai-life-rescue-$stamp" in s              # extracts to NEW folder
    assert "-Depth 3" in s                           # no full-profile crawl


def test_validator_saves_next_to_script_and_guards_app_down():
    s = read("validate_windows.py")
    assert "BASE=Path(__file__).resolve().parent" in s
    assert '(BASE/"validation-results.json")' in s
    assert "app is not running, so login/chat/memory tests were NOT attempted" in s
    assert 'user.lower() in ("y","n","yes","no")' in s  # Y-as-username guard


def test_benchmark_still_50_prompts():
    import validate_windows as v
    assert sum(len(x) for x in v.BENCH.values()) == 50
    assert len(v.BENCH) == 10
