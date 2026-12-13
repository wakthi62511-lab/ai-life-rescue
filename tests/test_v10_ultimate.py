"""v10 ultimate: unified version, data files csv/json/txt/xlsx, diagnostics,
wfList no-execute regression, escaped frontend fields, launcher guards."""
import io, json, pathlib, zipfile
from fastapi.testclient import TestClient
from backend.main import app

c = TestClient(app)
ROOT = pathlib.Path(__file__).resolve().parent.parent


def _up(name, data, ctype="application/octet-stream"):
    return c.post("/api/v10/data/analyse-file", files={"file": (name, data, ctype)})


def test_version_unified_v10():
    assert c.get("/api/health").json()["version"] == "12.6.1"
    assert ">v12.6.1<" in c.get("/").text
    d = c.get("/api/v10/diagnostics").json()
    assert d["version"] == "12.6.1" and d["badge"] == "v12.6.1"
    assert d["db_integrity"] == "ok" and "tasks" in d["tables"]


def test_data_csv_json_txt_real_samples():
    r = _up("sales.csv", b"city,sales\nDhaka,10\nDhaka,20\nKhulna,\nDhaka,10\n")
    d = r.json(); assert r.status_code == 200, r.text
    assert d["rows"] == 4 and d["summary"]["sales"]["mean"] == 13.3333
    assert d["cleaning"]["duplicate_rows"] == 1 and d["chart"]["y"] == "sales"
    d = _up("d.json", json.dumps([{"a": 1}, {"a": 3}]).encode()).json()
    assert d["summary"]["a"]["mean"] == 2.0
    d = _up("d.txt", b"name\tscore\nA\t5\nB\t15\n").json()
    assert d["summary"]["score"]["mean"] == 10.0
    d = _up("notes.txt", b"hello world\nsecond line\n").json()
    assert d["rows"] == 2 and "text" in d["columns"]


def _make_xlsx():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("xl/sharedStrings.xml",
                   '<?xml version="1.0"?><sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                   "<si><t>city</t></si><si><t>sales</t></si><si><t>Dhaka</t></si><si><t>Khulna</t></si></sst>")
        z.writestr("xl/worksheets/sheet1.xml",
                   '<?xml version="1.0"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                   "<sheetData>"
                   '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c></row>'
                   '<row r="2"><c r="A2" t="s"><v>2</v></c><c r="B2"><v>10</v></c></row>'
                   '<row r="3"><c r="A3" t="s"><v>3</v></c><c r="B3"><v>30</v></c></row>'
                   "</sheetData></worksheet>")
    return buf.getvalue()


def test_data_xlsx_real_parse_and_rejects():
    d = _up("book.xlsx", _make_xlsx()).json()
    assert d["rows"] == 2 and d["summary"]["sales"]["mean"] == 20.0
    assert d["preview"][0]["city"] == "Dhaka"
    assert _up("x.exe", b"MZ123").status_code == 400
    assert _up("x.xlsx", b"not zip").status_code == 400
    assert _up("x.json", b"{bad").status_code == 400
    assert _up("x.csv", b"").status_code == 400


def test_wflist_does_not_execute_and_frontend_escaped():
    js = (ROOT / "frontend/app.js").read_text()
    wf = js.split("async function wfList()")[1].split("async function")[0]
    assert "/run`" not in wf and "POST" not in wf and "/runs" in wf
    assert "esc(p.key)" in js and "esc(x.name)" in js and "esc(d.path)" in js
    assert "/api/v10/data/analyse-file" in js and ".xlsx" in js


def test_windows_launchers_port_and_health_guards():
    run = (ROOT / "run.bat").read_text()
    setup = (ROOT / "setup-and-run.bat").read_text()
    for s in (run, setup):
        assert "127.0.0.1:8000/api/health" in s
        assert "LISTENING" in s and "Port 8000 is used by another program" in s
    assert "v12.6.1" in run


def test_identity_still_exact_v10():
    d = c.post("/api/chat", json={"message": "তুমি কি Llama?"}).json()
    assert d["reply"].startswith("I am AI LIFE RESCUE, your personal AI assistant.")
