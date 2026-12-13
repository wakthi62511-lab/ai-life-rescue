"""v7.1 validation/repair regressions (2026-12-12).

Covers the three named failures as network-independent offline paths,
all seven agents' assignment/execution/error/recovery, and security gates.
No real network or model is required: failures are injected by monkeypatch.
"""
import io, socket

import pytest
from fastapi import HTTPException

import backend.hardening as hardening

from fastapi.testclient import TestClient

import backend.phase2 as phase2
from backend.main import app

client = TestClient(app)
AGENTS = ["research", "coding", "browser", "data", "content", "verification", "recovery"]


# --- 1. Browser status + extraction, offline ---
def test_browser_extract_offline_is_structured_not_500(monkeypatch):
    # Isolate extraction failure from DNS/SSRF validation: validation is
    # tested separately below with mocked DNS. Without this, an offline
    # runner fails in validate_public_url (400 Cannot resolve) before the
    # mocked extraction failure is ever reached.
    monkeypatch.setattr(phase2, "validate_public_url", lambda url: url)
    monkeypatch.setattr(phase2, "playwright_available", lambda: False)
    def boom(url):
        raise ConnectionError("offline simulated")
    monkeypatch.setattr(phase2, "_extract_requests", boom)
    r = client.post("/api/browser/extract", json={"url": "https://example.com"})
    assert r.status_code == 200
    d = r.json()
    assert d["engine"] == "unavailable" and d["ok"] is False
    assert d["error"] and d["rescue"] and d["text"] == "" and d["links"] == []


def test_browser_extract_ssrf_still_blocked():
    for url in ("http://127.0.0.1/", "http://localhost/", "file:///etc/passwd"):
        r = client.post("/api/browser/extract", json={"url": url})
        assert r.status_code in (400, 403), (url, r.status_code)


# --- 1b. DNS / SSRF validation, mocked DNS (no real network) ---
def _addrinfo(ip):
    fam = socket.AF_INET6 if ":" in ip else socket.AF_INET
    return [(fam, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", (ip, 443))]


def test_validate_public_url_dns_failure_is_400(monkeypatch):
    def no_dns(host, port, proto=0):
        raise socket.gaierror("Name or service not known (simulated offline)")
    monkeypatch.setattr(hardening.socket, "getaddrinfo", no_dns)
    with pytest.raises(HTTPException) as ei:
        hardening.validate_public_url("https://example.com")
    assert ei.value.status_code == 400 and "Cannot resolve" in ei.value.detail
    # Same through the endpoint: structured 400, never 500, never extracted.
    r = client.post("/api/browser/extract", json={"url": "https://example.com"})
    assert r.status_code == 400 and "Cannot resolve" in r.json()["detail"]


def test_validate_public_url_private_ip_via_dns_rejected(monkeypatch):
    for ip in ("10.0.0.5", "192.168.1.10", "172.16.0.9", "127.0.0.1", "::1", "169.254.169.254"):
        monkeypatch.setattr(hardening.socket, "getaddrinfo",
                            lambda h, p, proto=0, ip=ip: _addrinfo(ip))
        with pytest.raises(HTTPException) as ei:
            hardening.validate_public_url("https://rebind.example.com")
        assert ei.value.status_code == 403, ip


def test_validate_public_url_mixed_public_and_private_rejected(monkeypatch):
    # DNS-rebinding style answer: one public + one private must still block.
    monkeypatch.setattr(hardening.socket, "getaddrinfo",
                        lambda h, p, proto=0: _addrinfo("93.184.216.34") + _addrinfo("10.0.0.5"))
    with pytest.raises(HTTPException) as ei:
        hardening.validate_public_url("https://mixed.example.com")
    assert ei.value.status_code == 403


def test_validate_public_url_public_dns_ok_and_literal_private_blocked(monkeypatch):
    monkeypatch.setattr(hardening.socket, "getaddrinfo",
                        lambda h, p, proto=0: _addrinfo("93.184.216.34"))
    assert hardening.validate_public_url("https://example.com") == "https://example.com"
    # Literal private IPs need no DNS and stay blocked even offline.
    def no_dns(host, port, proto=0):
        raise AssertionError("DNS must not be consulted for literal IPs")
    monkeypatch.setattr(hardening.socket, "getaddrinfo", no_dns)
    for url in ("http://192.168.0.1/", "http://10.1.2.3/", "http://[::1]/"):
        with pytest.raises(HTTPException) as ei:
            hardening.validate_public_url(url)
        assert ei.value.status_code == 403, url


# --- 2. Deep research offline ---
def test_deep_research_offline_has_summary_and_no_fake_citations(monkeypatch):
    def boom(query, max_n=5):
        raise ConnectionError("search unreachable simulated")
    monkeypatch.setattr(phase2, "ddg_search", boom)
    d = client.post("/api/research/deep", json={"query": "anything", "max_sources": 3}).json()
    assert d["summary"] and "nothing was researched" in d["summary"]
    assert d["citations"] == [] and d["sources"] == []
    assert d["error"] and d["rescue"]


def test_deep_research_empty_sources_honest(monkeypatch):
    monkeypatch.setattr(phase2, "ddg_search", lambda q, max_n=5: [])
    d = client.post("/api/research/deep", json={"query": "zzz", "max_sources": 3}).json()
    assert d["summary"] and d["citations"] == [] and d["error"]


# --- 3. Advanced verification + rescue offline ---
def test_advanced_verify_kinds():
    assert client.post("/api/verify/advanced", json={"text": "x = 1\nprint(x)", "kind": "python"}).json()["passed"]
    assert not client.post("/api/verify/advanced", json={"text": "def broken(:", "kind": "python"}).json()["passed"]
    assert client.post("/api/verify/advanced", json={"text": '{"a":1}', "kind": "json"}).json()["passed"]
    assert not client.post("/api/verify/advanced", json={"text": "{bad", "kind": "json"}).json()["passed"]
    assert not client.post("/api/verify/advanced", json={"text": "", "kind": "text"}).json()["passed"]
    assert not client.post("/api/verify/advanced",
                           json={"text": "TODO guaranteed 100% success", "kind": "text"}).json()["passed"]


def test_rescue_fetch_offline_honest(monkeypatch):
    def boom(url, timeout=15, headers=None):
        raise ConnectionError("offline simulated")
    monkeypatch.setattr(phase2, "safe_get", boom)
    monkeypatch.setattr(phase2, "validate_public_url", lambda url: url)
    d = client.post("/api/rescue/fetch", json={"url": "https://example.com", "max_retries": 2}).json()
    assert d["ok"] is False and len(d["attempts"]) == 2 and d["rescue"]
    assert d["verification"]["passed"] is False and d["text"] == ""


# --- 4. All seven agents: assignment, execution, output, error, recovery ---
def test_all_seven_agents_assigned_by_planner():
    cases = {
        "research": "research the market and find competitors",
        "coding": "build an app with python code",
        "browser": "visit the website online and fill the form",
        "data": "analyse the csv data and chart numbers",
        "content": "write a post document",
        "recovery": "recover from this error and retry, it is broken",
    }
    for agent, title in cases.items():
        steps = client.post("/api/plan", json={"title": title}).json()["steps"]
        got = {s["agent"] for s in steps}
        assert agent in got, (agent, steps)
        assert "verification" in got  # verification always appended


def test_all_seven_agents_execute_in_parallel():
    d = client.post("/api/agents/parallel", json={
        "goal": "v7.1 agent validation",
        "subtasks": [{"title": f"{a} validation subtask", "agent": a} for a in AGENTS]}).json()
    assert d["parallel_agents"] == 7
    assert {r["agent"] for r in d["results"]} == set(AGENTS)
    for r in d["results"]:
        assert r["status"] == "completed" and r["output"]
        # VM has no model -> labelled offline-plan; owner PC -> ollama.
        # v9.2 research -> web-research / web-unavailable. Never faked.
        assert r["mode"] in ("ollama", "offline-plan", "web-research", "web-unavailable")
        if r["mode"] == "offline-plan":
            assert "not fabricated" in r["output"]
    assert d["verification"]["passed"] is True and d["status"] == "completed"


def test_unknown_agent_rejected_and_missing_task_404():
    r = client.post("/api/agents/parallel", json={
        "goal": "x", "subtasks": [{"title": "t", "agent": "not-an-agent"}]})
    assert r.status_code == 400
    assert client.post("/api/tasks/nope123/run").status_code == 404
    assert client.get("/api/tasks/nope123/timeline").status_code == 404


def test_task_run_recovery_offline_and_timeline():
    t = client.post("/api/tasks", json={"title": "recover from error and retry"}).json()
    assert t["agent"] == "recovery"
    d = client.post(f"/api/tasks/{t['id']}/run").json()
    assert d["status"] in ("completed", "failed") and d["output"] and d["verification"]
    if d["mode"] == "rescue-offline-plan":
        assert "NOT fabricated" in d["output"]
    tl = client.get(f"/api/tasks/{t['id']}/timeline").json()
    stages = [e["stage"] for e in tl["events"]]
    assert stages[:3] == ["received", "planning", "assigned"]
    assert "verification" in stages and "completion" in stages or "failed" in str(tl)


# --- 5. Security gates ---
def test_security_unauth_csrf_ssrf_upload():
    raw = TestClient(app)
    raw.cookies.clear()
    assert raw.get("/api/memory").status_code == 401
    # authenticated cookie but no CSRF header on a write
    no_csrf = TestClient(app)
    no_csrf.headers.pop("X-CSRF-Token", None)
    r = no_csrf.post("/api/memory", json={"key": "v71", "value": "x"})
    assert r.status_code in (400, 401, 403)
    # SSRF via rescue/research fetch paths stays blocked or honest-failed, never ok
    d = client.post("/api/rescue/fetch", json={"url": "http://127.0.0.1/", "max_retries": 1})
    assert d.status_code >= 400 or d.json().get("ok") is not True
    # upload validation: bad type and oversized
    r = client.post("/api/files/upload", files={"file": ("x.exe", io.BytesIO(b"MZ"), "application/octet-stream")})
    assert r.status_code == 400
    r = client.post("/api/files/upload",
                    files={"file": ("big.txt", io.BytesIO(b"a" * (5 * 1024 * 1024 + 1)), "text/plain")})
    assert r.status_code == 400


def test_backup_create_and_restore_guard():
    r = client.post("/api/admin/backup")
    assert r.status_code == 200 and r.json()["ok"] and r.json()["validation"]["integrity"] == "ok"
    # restore without confirm is refused; traversal name is contained/refused
    assert client.post("/api/admin/backup/restore",
                       json={"file": r.json()["file"], "confirm": False}).status_code == 400
    bad = client.post("/api/admin/backup/restore", json={"file": "../../etc/passwd", "confirm": True})
    assert bad.status_code in (400, 403, 404, 500) or bad.json().get("ok") is not True

def test_backup_dir_readonly_fallback(tmp_path, monkeypatch):
    # QA failure mode: configured backup dir read-only/uncreatable.
    import backend.hardening as h
    monkeypatch.setattr(h, "BACKUP_DIR", tmp_path / "nope" / "backups")
    monkeypatch.setattr(h, "_backup_dir_cache", None)
    # make first candidate uncreatable: parent is a file
    (tmp_path / "nope").write_text("file not dir")
    d = h.get_backup_dir()
    assert d.exists() and (d / ".probe2").write_bytes(b"x") == 1
    (d / ".probe2").unlink()
    monkeypatch.setattr(h, "_backup_dir_cache", None)
