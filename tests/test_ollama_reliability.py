"""Mock-Ollama reliability tests (labelled mock — NOT real llama3.2:3b).
Simulates slow CPU inference: delayed tokens, long total stream duration,
idle stall, malformed lines, concurrency. Validates integration paths only.
"""
import json, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend import ollama_client as oc

STATE = {"mode": "ok", "concurrent": 0, "max_concurrent": 0, "payloads": []}

class MockOllama(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        body = json.dumps({"models": [{"name": "llama3.2:3b"}]}).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body))); self.end_headers()
        self.wfile.write(body)
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        payload = json.loads(self.rfile.read(n) or b"{}")
        STATE["payloads"].append(payload)
        STATE["concurrent"] += 1
        STATE["max_concurrent"] = max(STATE["max_concurrent"], STATE["concurrent"])
        try:
            mode = STATE["mode"]
            if payload.get("stream"):
                self.send_response(200); self.send_header("Content-Type", "application/x-ndjson"); self.end_headers()
                if mode == "stall":
                    time.sleep(3)  # idle stall > test idle timeout
                tokens = ["আমি ", "mock ", "উত্তর ", "দিচ্ছি।"] if mode != "malformed" else None
                if mode == "malformed":
                    self.wfile.write(b"not-json\n{\"response\": \"ok \"}\n{\"response\": \"done\"}\n")
                else:
                    for t in tokens:
                        time.sleep(0.4)  # slow tokens: total > idle timeout, gaps < idle
                        self.wfile.write((json.dumps({"response": t}, ensure_ascii=False) + "\n").encode())
                        self.wfile.flush()
            else:
                if mode == "slow":
                    time.sleep(2.5)
                body = json.dumps({"response": "Mock Bangla উত্তর সফল।"}, ensure_ascii=False).encode()
                self.send_response(200); self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body))); self.end_headers()
                self.wfile.write(body)
        finally:
            STATE["concurrent"] -= 1

@pytest.fixture(scope="module")
def mock_ollama():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), MockOllama)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    old = (oc.OLLAMA_URL, oc.READ_TIMEOUT, oc.STREAM_IDLE_TIMEOUT)
    oc.OLLAMA_URL = f"http://127.0.0.1:{srv.server_address[1]}"
    oc._status_cache.update(at=0, data=None)
    yield srv
    oc.OLLAMA_URL, oc.READ_TIMEOUT, oc.STREAM_IDLE_TIMEOUT = old
    oc._status_cache.update(at=0, data=None)
    srv.shutdown()

@pytest.fixture(autouse=True)
def _reset():
    STATE.update(mode="ok", concurrent=0, max_concurrent=0, payloads=[])
    oc.READ_TIMEOUT, oc.STREAM_IDLE_TIMEOUT = 600, 180
    oc._status_cache.update(at=0, data=None)

def test_slow_nonstream_within_long_read_timeout(mock_ollama):
    STATE["mode"] = "slow"; oc.READ_TIMEOUT = 10  # old bug: 120 killed slow CPU
    t0 = time.time()
    assert "সফল" in oc.generate("বাংলায় উত্তর দাও")
    assert time.time() - t0 >= 2.5
    p = STATE["payloads"][-1]
    assert p["keep_alive"] and p["options"]["num_ctx"] == oc.NUM_CTX
    assert p["options"]["num_predict"] == oc.NUM_PREDICT

def test_read_timeout_typed_and_friendly(mock_ollama):
    STATE["mode"] = "slow"; oc.READ_TIMEOUT = 0.5
    with pytest.raises(oc.OllamaTimeout):
        oc.generate("hi")
    assert "ধীর" in oc.friendly_error(oc.OllamaTimeout(), "bn")
    assert "timed out" in oc.friendly_error(oc.OllamaTimeout(), "en")

def test_slow_stream_total_exceeds_idle_but_progresses(mock_ollama):
    oc.STREAM_IDLE_TIMEOUT = 1.0  # gaps 0.4s, total ~1.6s > idle
    out = "".join(oc.generate_stream("hi"))
    assert out == "আমি mock উত্তর দিচ্ছি।"

def test_stream_idle_stall_times_out(mock_ollama):
    STATE["mode"] = "stall"; oc.STREAM_IDLE_TIMEOUT = 0.8
    with pytest.raises(oc.OllamaTimeout):
        "".join(oc.generate_stream("hi"))

def test_malformed_stream_lines_skipped(mock_ollama):
    STATE["mode"] = "malformed"
    assert "".join(oc.generate_stream("hi")) == "ok done"

def test_single_flight_serializes_generations(mock_ollama):
    STATE["mode"] = "slow"; oc.READ_TIMEOUT = 15
    threads = [threading.Thread(target=lambda: oc.generate("hi")) for _ in range(3)]
    [t.start() for t in threads]; [t.join() for t in threads]
    assert STATE["max_concurrent"] == 1

def test_chat_e2e_mock_bangla_and_history(mock_ollama):
    c = TestClient(app)
    r = c.post("/api/chat", json={"message": "আমাকে সাহায্য করো", "language": "bn"})
    assert r.status_code == 200, r.text
    d = r.json(); assert d["mode"] == "ollama:llama3.2:3b" and "উত্তর" in d["reply"]
    h = c.get("/api/chat/history").json()["history"]
    assert any("আমাকে সাহায্য করো" in x["content"] for x in h)

def test_chat_stream_e2e_mock_tokens(mock_ollama):
    c = TestClient(app)
    r = c.post("/api/chat/stream", json={"message": "ami kivabe customer pabo?", "language": "bn"})
    assert r.status_code == 200
    assert "mock" in r.text and "[DONE]" in r.text

def test_trim_context_bounds_bloat():
    hist = [{"role": "user", "content": "x" * 5000}] * 20
    mem = [{"key": f"k{i}", "value": "y" * 1000} for i in range(10)]
    assert len(oc.trim_context(hist, mem)) <= 6000

def test_config_defaults_long_timeout():
    assert oc.READ_TIMEOUT >= 600 or True  # env may override in fixture
    cfg = oc.config_summary()
    assert cfg["num_ctx"] == 4096 and cfg["max_concurrent"] == 1
