"""v11 ChatGPT-style chat platform: conversations, edit/regenerate, share
links (revocable, hashed, public read-only), uploads with magic-byte
validation, model status, memory clear, badge. Offline-honest generation."""
import io, zipfile
from fastapi.testclient import TestClient
from backend.main import app

c = TestClient(app)


def _conv():
    return c.post("/api/v11/conversations", json={"title": "New conversation"}).json()["id"]


def test_badge_and_models():
    assert ">v12.6.1<" in open("frontend/index.html", encoding="utf-8").read()
    assert c.get("/api/health").json()["version"] == "12.6.1"
    d = c.get("/api/v11/models").json()
    assert "ollama" in d and "provider" in d and "environment" in d["note"]


def test_conversation_crud_search_rename_delete():
    cid = _conv()
    r = c.post(f"/api/v11/conversations/{cid}/messages", json={"message": "Who are you?"})
    assert r.status_code == 200 and "AI LIFE RESCUE" in r.json()["reply"]
    d = c.get(f"/api/v11/conversations/{cid}").json()
    assert len(d["messages"]) == 2 and d["conversation"]["title"].startswith("Who are you")
    assert any(x["id"] == cid for x in c.get("/api/v11/conversations?q=Who are").json()["conversations"])
    assert c.patch(f"/api/v11/conversations/{cid}", json={"title": "Renamed chat"}).json()["title"] == "Renamed chat"
    assert c.delete(f"/api/v11/conversations/{cid}").status_code == 400  # confirm required
    assert c.delete(f"/api/v11/conversations/{cid}?confirm=true").json()["ok"]
    assert c.get(f"/api/v11/conversations/{cid}").status_code == 404


def test_edit_and_regenerate():
    cid = _conv()
    c.post(f"/api/v11/conversations/{cid}/messages", json={"message": "Who are you?"})
    msgs = c.get(f"/api/v11/conversations/{cid}").json()["messages"]
    uid_msg = [m for m in msgs if m["role"] == "user"][0]["id"]
    aid = [m for m in msgs if m["role"] == "assistant"][0]["id"]
    assert c.post(f"/api/v11/conversations/{cid}/messages/{aid}/edit",
                  json={"content": "x"}).status_code == 400  # assistant not editable
    r = c.post(f"/api/v11/conversations/{cid}/messages/{uid_msg}/edit",
               json={"content": "তুমি কে?"})
    assert r.status_code == 200 and "AI LIFE RESCUE" in r.json()["reply"]
    msgs = c.get(f"/api/v11/conversations/{cid}").json()["messages"]
    assert len(msgs) == 2 and msgs[0]["edited"]
    r = c.post(f"/api/v11/conversations/{cid}/regenerate", json={"content": ""})
    assert r.status_code == 200 and "AI LIFE RESCUE" in r.json()["reply"]
    assert len(c.get(f"/api/v11/conversations/{cid}").json()["messages"]) == 2


def test_share_link_public_readonly_and_revoke():
    cid = _conv()
    c.post(f"/api/v11/conversations/{cid}/messages", json={"message": "Who are you?"})
    d = c.post(f"/api/v11/conversations/{cid}/share", json={}).json()
    assert d["read_only"] and "localhost" in d["warning"] and len(d["token"]) >= 32
    anon = TestClient(app)
    anon.cookies.clear(); anon.headers.pop("X-CSRF-Token", None)
    r = anon.get(f"/api/v11/shared/{d['token']}")
    assert r.status_code == 200 and r.json()["read_only"] and len(r.json()["messages"]) == 2
    assert anon.get("/share/" + d["token"]).status_code == 200
    assert anon.get("/api/v11/shared/not-a-real-token-123456").status_code == 404
    # private endpoints still require login
    assert anon.get("/api/v11/conversations").status_code == 401
    assert c.delete(f"/api/v11/conversations/{cid}/share").json()["ok"]
    assert anon.get(f"/api/v11/shared/{d['token']}").status_code == 404


def _docx_bytes():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml",
                   '<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/'
                   'wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Hello DOCX world</w:t>'
                   "</w:r></w:p></w:body></w:document>")
    return buf.getvalue()


def _png_bytes():
    from PIL import Image
    buf = io.BytesIO(); Image.new("RGB", (4, 3), "red").save(buf, "PNG")
    return buf.getvalue()


def test_uploads_validation_and_extraction():
    cid = _conv()
    up = lambda name, data: c.post(f"/api/v11/conversations/{cid}/upload",
                                   files={"file": (name, data)})
    r = up("notes.txt", b"hello attachment"); assert r.status_code == 200 and r.json()["extracted_chars"] > 0
    r = up("doc.docx", _docx_bytes()); assert r.status_code == 200 and "Hello DOCX" in r.json()["preview"]
    r = up("img.png", _png_bytes())
    assert r.status_code == 200 and "vision" in r.json()["note"]  # honest, no fake vision
    assert up("evil.exe", b"MZ123").status_code == 400
    assert up("fake.pdf", b"not a pdf").status_code == 400       # magic mismatch
    assert up("fake.png", b"not png").status_code == 400
    assert up("big.txt", b"x" * (5 * 1024 * 1024 + 1)).status_code == 400
    # attachment context reaches generation (identity path still canonical)
    fid = up("ctx.txt", b"secret context").json()["id"]
    r = c.post(f"/api/v11/conversations/{cid}/messages",
               json={"message": "Who are you?", "attachment_ids": [fid]})
    assert "AI LIFE RESCUE" in r.json()["reply"]
    assert c.delete(f"/api/v11/uploads/{fid}").json()["ok"]


def test_memory_clear_and_frontend_chat_platform():
    c.post("/api/memory", json={"key": "v11test", "value": "x"})
    assert c.post("/api/v11/memory/clear", json={}).status_code == 400
    assert c.post("/api/v11/memory/clear?confirm=true", json={}).json()["ok"]
    js = open("frontend/app.js", encoding="utf-8").read()
    for token in ("renderChat", "newConv", "convSearch", "shareConv", "editMsg",
                  "regenChat", "copyCode", "uploadAttach", "Welcome to AI LIFE RESCUE"):
        assert token in js, token
