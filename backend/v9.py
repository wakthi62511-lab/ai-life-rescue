"""AI LIFE RESCUE v9 — ultimate gaps: automation workflows, system health/
recovery, data JSON/chart/cleaning, citation verification, builder isolated
validation, memory export/import controls.

Honesty: workflow steps are an allowlist of safe local actions only;
sensitive steps (send/publish/pay/delete/shell) are rejected at creation.
No step pretends external execution. All rows user-isolated.
"""
import ast, json, os, re, shutil, sqlite3, statistics, uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.hardening import uid as _uid, audit, get_backup_dir
from backend.orchestration import is_secret

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.environ.get("ALR_DB", ROOT / "ai_life_rescue.db"))
router = APIRouter()
VERSION = "v9"

def db():
    c = sqlite3.connect(DB_PATH, timeout=30)
    c.execute("PRAGMA journal_mode=WAL"); c.execute("PRAGMA busy_timeout=30000")
    c.row_factory = sqlite3.Row
    return c

def now():
    return datetime.now(timezone.utc).isoformat()

def ensure_tables():
    c = db()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS workflows(id TEXT PRIMARY KEY,user_id TEXT,name TEXT,
      trigger_type TEXT,trigger_value TEXT,steps TEXT,enabled INTEGER DEFAULT 1,
      retry_limit INTEGER DEFAULT 1,created TEXT,updated TEXT);
    CREATE TABLE IF NOT EXISTS workflow_runs(id TEXT PRIMARY KEY,workflow_id TEXT,
      user_id TEXT,status TEXT,detail TEXT,started TEXT,finished TEXT);
    CREATE INDEX IF NOT EXISTS idx_wf_user ON workflows(user_id,created);
    CREATE INDEX IF NOT EXISTS idx_wfrun_wf ON workflow_runs(workflow_id,started);
    """)
    c.commit(); c.close()

# ---------------- Automation workflows ----------------
SAFE_STEPS = {"create_task", "log", "memory_set", "research_note", "plan_only"}
SENSITIVE_RE = re.compile(r"\b(send|email|publish|pay|delete|shell|exec|purchase|transfer)\b", re.I)

class WorkflowIn(BaseModel):
    name: str; trigger_type: str = "manual"; trigger_value: str = ""
    steps: list[dict] = []; retry_limit: int = 1
class RunWorkflowIn(BaseModel):
    confirm: bool = False

def _validate_steps(steps):
    if not steps or len(steps) > 20:
        raise HTTPException(400, "workflow needs 1-20 steps")
    for s in steps:
        action = str(s.get("action", ""))
        if action not in SAFE_STEPS:
            raise HTTPException(400, f"step action '{action}' not in safe allowlist {sorted(SAFE_STEPS)}; sensitive/external actions are never automated")
        blob = json.dumps(s)
        if is_secret(blob):
            raise HTTPException(400, "step contains a secret-like value — refused")
        cond = s.get("condition")
        if cond and cond not in ("always", "previous_ok", "previous_failed"):
            raise HTTPException(400, "condition must be always|previous_ok|previous_failed")

@router.post("/api/v9/workflows")
def create_workflow(b: WorkflowIn):
    ensure_tables(); _validate_steps(b.steps)
    if b.trigger_type not in ("manual", "schedule", "event"):
        raise HTTPException(400, "trigger_type must be manual|schedule|event")
    wid = uuid.uuid4().hex[:12]; c = db()
    c.execute("INSERT INTO workflows(id,user_id,name,trigger_type,trigger_value,steps,enabled,retry_limit,created,updated) VALUES(?,?,?,?,?,?,?,?,?,?)",
              (wid, _uid(), b.name[:200], b.trigger_type, b.trigger_value[:200],
               json.dumps(b.steps), 1, max(0, min(b.retry_limit, 3)), now(), now()))
    c.commit(); c.close(); audit("workflow_create", wid)
    return {"id": wid, "name": b.name, "trigger_type": b.trigger_type, "steps": len(b.steps)}

@router.get("/api/v9/workflows")
def list_workflows():
    ensure_tables(); c = db()
    rows = [dict(r) for r in c.execute("SELECT * FROM workflows WHERE user_id=? ORDER BY created DESC", (_uid(),))]
    c.close()
    for r in rows: r["steps"] = json.loads(r["steps"])
    return {"workflows": rows}

@router.delete("/api/v9/workflows/{wid}")
def delete_workflow(wid: str, confirm: bool = False):
    if not confirm: raise HTTPException(400, "confirm=true required")
    ensure_tables(); c = db()
    cur = c.execute("DELETE FROM workflows WHERE id=? AND user_id=?", (wid, _uid()))
    c.commit(); c.close()
    if not cur.rowcount: raise HTTPException(404, "workflow not found")
    audit("workflow_delete", wid); return {"deleted": wid}

def _run_step(c, step):
    action, args = step["action"], step.get("args") or {}
    if action == "create_task":
        tid = uuid.uuid4().hex[:12]
        c.execute("INSERT INTO tasks(id,title,description,status,progress,agent,output,created,updated,user_id) VALUES(?,?,?,?,?,?,?,?,?,?)",
                  (tid, str(args.get("title", "Workflow task"))[:200], str(args.get("description", ""))[:2000],
                   "pending", 0, "content", "", now(), now(), _uid()))
        return {"task_id": tid}
    if action == "log":
        c.execute("INSERT INTO logs(event,detail,created,user_id) VALUES(?,?,?,?)",
                  ("workflow", str(args.get("message", ""))[:500], now(), _uid()))
        return {"logged": True}
    if action == "memory_set":
        key, value = str(args.get("key", ""))[:100], str(args.get("value", ""))[:2000]
        if not key or is_secret(key + value): raise ValueError("memory key missing or secret-like")
        # memory table: UNIQUE(key) legacy + user_id column (hardening migration)
        cols = {r[1] for r in c.execute("PRAGMA table_info(memory)")}
        if "user_id" in cols:
            ex = c.execute("SELECT id FROM memory WHERE key=? AND user_id=?", (key, _uid())).fetchone()
            if ex: c.execute("UPDATE memory SET value=?,updated=? WHERE id=?", (value, now(), ex["id"]))
            else: c.execute("INSERT INTO memory(id,key,value,category,created,updated,user_id) VALUES(?,?,?,?,?,?,?)",
                            (uuid.uuid4().hex[:12], key, value, "workflow", now(), now(), _uid()))
        return {"memory_key": key}
    if action == "research_note":
        rid = uuid.uuid4().hex[:12]
        c.execute("INSERT INTO research(id,title,notes,source,created,user_id) VALUES(?,?,?,?,?,?)",
                  (rid, str(args.get("title", "Workflow note"))[:200], str(args.get("notes", ""))[:4000],
                   "workflow", now(), _uid()))
        return {"research_id": rid}
    if action == "plan_only":
        return {"plan": str(args.get("goal", ""))[:500], "note": "draft only, nothing executed externally"}
    raise ValueError(f"unknown step {action}")

@router.post("/api/v9/workflows/{wid}/run")
def run_workflow(wid: str, b: RunWorkflowIn = RunWorkflowIn()):
    ensure_tables(); c = db()
    w = c.execute("SELECT * FROM workflows WHERE id=? AND user_id=?", (wid, _uid())).fetchone()
    if not w: c.close(); raise HTTPException(404, "workflow not found")
    w = dict(w); steps = json.loads(w["steps"]); _validate_steps(steps)
    rid = uuid.uuid4().hex[:12]; started = now()
    results, prev_ok = [], True
    for i, step in enumerate(steps):
        cond = step.get("condition", "always")
        if (cond == "previous_ok" and not prev_ok) or (cond == "previous_failed" and prev_ok):
            results.append({"step": i, "action": step["action"], "status": "skipped-condition"})
            continue
        ok, detail = False, None
        for attempt in range(w["retry_limit"] + 1):
            try:
                detail = _run_step(c, step); c.commit(); ok = True; break
            except Exception as e:
                c.rollback(); detail = {"error": str(e)[:300], "attempt": attempt}
        results.append({"step": i, "action": step["action"],
                        "status": "ok" if ok else "failed", "detail": detail})
        prev_ok = ok
    status = "completed" if all(r["status"] in ("ok", "skipped-condition") for r in results) else "partial"
    c.execute("INSERT INTO workflow_runs(id,workflow_id,user_id,status,detail,started,finished) VALUES(?,?,?,?,?,?,?)",
              (rid, wid, _uid(), status, json.dumps(results), started, now()))
    c.commit(); c.close(); audit("workflow_run", f"{wid} {status}")
    return {"run_id": rid, "workflow_id": wid, "status": status, "steps": results,
            "note": "safe local actions only; no external/sensitive action executed"}

@router.get("/api/v9/workflows/{wid}/runs")
def workflow_runs(wid: str):
    ensure_tables(); c = db()
    rows = [dict(r) for r in c.execute(
        "SELECT * FROM workflow_runs WHERE workflow_id=? AND user_id=? ORDER BY started DESC LIMIT 50",
        (wid, _uid()))]; c.close()
    for r in rows: r["detail"] = json.loads(r["detail"])
    return {"runs": rows}

@router.post("/api/v9/workflows/run-due")
def workflows_run_due():
    """Schedule-trigger workflows whose trigger_value (ISO time) is due.
    Bounded: max 10 per call, each run recorded; never loops."""
    ensure_tables(); c = db()
    due = [dict(r) for r in c.execute(
        "SELECT id FROM workflows WHERE user_id=? AND enabled=1 AND trigger_type='schedule' AND trigger_value<=? LIMIT 10",
        (_uid(), now()))]; c.close()
    out = []
    for w in due:
        out.append(run_workflow(w["id"]))
    return {"ran": len(out), "runs": out}

# ---------------- System health / recovery ----------------
@router.get("/api/v9/system/health")
def system_health():
    c = db()
    integrity = c.execute("PRAGMA integrity_check").fetchone()[0]
    fk = c.execute("PRAGMA foreign_key_check").fetchall()
    tables = {}
    for (name,) in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"):
        try: tables[name] = c.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
        except Exception: tables[name] = None
    c.close()
    try:
        bdir = get_backup_dir(); backup_ok = os.access(bdir, os.W_OK)
    except Exception:
        bdir, backup_ok = None, False
    disk = shutil.disk_usage(ROOT)
    suggestions = []
    if integrity != "ok": suggestions.append("DB integrity not ok: restore latest verified backup (admin, confirm-gated).")
    if not backup_ok: suggestions.append("Backup dir not writable: check ALR_BACKUP_DIR permissions.")
    if disk.free < 500 * 1024 * 1024: suggestions.append("Low disk space (<500MB free).")
    try:
        from backend.ollama_client import status as _os
        ollama = _os()
    except Exception as e:
        ollama = {"available": False, "models": [], "error": str(e)[:200]}
    if not ollama.get("models"):
        suggestions.append("No local model: start Ollama + ollama pull llama3.2:3b for real AI (fallback is honest, not AI).")
    return {"version": VERSION, "db_integrity": integrity, "fk_violations": len(fk),
            "tables": tables, "backup_dir": str(bdir) if bdir else None, "backup_writable": backup_ok,
            "disk_free_mb": round(disk.free / 1048576), "ollama": ollama,
            "recovery_suggestions": suggestions,
            "status": "healthy" if integrity == "ok" and backup_ok else "degraded"}

# ---------------- Data: JSON / chart / cleaning ----------------
class DataIn(BaseModel):
    data: str; format: str = "json"

def _rows_from(b: DataIn):
    if len(b.data) > 2_000_000: raise HTTPException(400, "data too large (max 2MB)")
    if b.format == "json":
        try: parsed = json.loads(b.data)
        except Exception: raise HTTPException(400, "invalid JSON")
        if isinstance(parsed, dict): parsed = [parsed]
        if not isinstance(parsed, list) or not parsed or not all(isinstance(r, dict) for r in parsed):
            raise HTTPException(400, "JSON must be an object or list of objects")
        return parsed
    raise HTTPException(400, "format must be json (CSV uses /api/data/csv)")

@router.post("/api/v9/data/analyse")
def data_analyse(b: DataIn):
    rows = _rows_from(b)
    cols = sorted({k for r in rows for k in r})
    summary, cleaning = {}, {"missing_cells": 0, "duplicate_rows": 0, "type_issues": []}
    seen = set()
    for r in rows:
        key = json.dumps(r, sort_keys=True, default=str)
        if key in seen: cleaning["duplicate_rows"] += 1
        seen.add(key)
        for col in cols:
            if r.get(col) in (None, ""): cleaning["missing_cells"] += 1
    for col in cols:
        vals = [r[col] for r in rows if isinstance(r.get(col), (int, float)) and not isinstance(r.get(col), bool)]
        if vals:
            summary[col] = {"type": "numeric", "count": len(vals),
                            "mean": round(statistics.mean(vals), 4), "min": min(vals),
                            "max": max(vals), "median": round(statistics.median(vals), 4),
                            "stdev": round(statistics.pstdev(vals), 4) if len(vals) > 1 else 0}
        else:
            vals_s = [str(r[col]) for r in rows if r.get(col) not in (None, "")]
            summary[col] = {"type": "text", "count": len(vals_s), "unique": len(set(vals_s)),
                            "top": max(set(vals_s), key=vals_s.count) if vals_s else None}
    return {"rows": len(rows), "columns": cols, "summary": summary, "cleaning": cleaning}

@router.post("/api/v9/data/chart")
def data_chart(b: DataIn, x: str = "", y: str = ""):
    rows = _rows_from(b)
    if not x or not y: raise HTTPException(400, "x and y column names required")
    series = [{"x": r.get(x), "y": r.get(y)} for r in rows
              if isinstance(r.get(y), (int, float))][:200]
    if not series: raise HTTPException(400, f"no numeric '{y}' values for chart")
    return {"chart_type": "bar", "x": x, "y": y, "series": series,
            "note": "chart data only — frontend renders; no fabricated values"}

# ---------------- Citation verification ----------------
class CiteIn(BaseModel):
    text: str; sources: list[str] = []

@router.post("/api/v9/research/verify-citations")
def verify_citations(b: CiteIn):
    cited = sorted({int(n) for n in re.findall(r"\[(\d+)\]", b.text)})
    urls = re.findall(r"https?://[^\s)\]]+", b.text)
    known = set(b.sources)
    return {"cited_numbers": cited, "source_count": len(b.sources),
            "out_of_range": [n for n in cited if n < 1 or n > len(b.sources)],
            "urls_in_text": urls,
            "urls_not_in_sources": [u for u in urls if u not in known],
            "passed": all(1 <= n <= len(b.sources) for n in cited) and all(u in known for u in urls),
            "note": "structural citation check only — not fact-checking"}

# ---------------- Builder isolated validation ----------------
class ValidateIn(BaseModel):
    code: str; language: str = "python"; requirements: str = ""

@router.post("/api/v9/builder/validate")
def builder_validate(b: ValidateIn):
    """Static validation only — untrusted code is NEVER executed here."""
    issues = []
    if len(b.code) > 200_000: raise HTTPException(400, "code too large")
    if b.language == "python":
        try: tree = ast.parse(b.code)
        except SyntaxError as e:
            return {"valid": False, "language": "python", "issues": [f"syntax: {e}"],
                    "executed": False}
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                mod = (node.module or "") if isinstance(node, ast.ImportFrom) else node.names[0].name
                if mod.split(".")[0] in ("os", "subprocess", "socket", "shutil", "sys"):
                    issues.append(f"imports {mod} — review before running anywhere")
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") in ("eval", "exec", "__import__"):
                issues.append(f"uses {node.func.id}() — dangerous, review required")
    elif b.language in ("javascript", "html"):
        if "<script" in b.code.lower() and "eval(" in b.code:
            issues.append("eval() in script — dangerous")
        if b.code.count("{") != b.code.count("}"):
            issues.append("unbalanced braces")
    else:
        raise HTTPException(400, "language must be python|javascript|html")
    deps = []
    for line in b.requirements.splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            deps.append({"requirement": line, "pinned": "==" in line})
    return {"valid": not any(i.startswith("syntax") for i in issues), "language": b.language,
            "issues": issues, "dependencies": deps, "executed": False,
            "note": "static check in isolation; code was not executed on this host"}

# ---------------- Memory export / import ----------------
@router.get("/api/v9/memory/export")
def memory_export():
    c = db()
    rows = [dict(r) for r in c.execute(
        "SELECT key,value,category,created,updated FROM memory WHERE user_id=?", (_uid(),))]
    c.close()
    return {"count": len(rows), "memory": rows,
            "note": "your memory only; contains no other user's data"}

class MemoryImportIn(BaseModel):
    memory: list[dict] = []; confirm: bool = False

@router.post("/api/v9/memory/import")
def memory_import(b: MemoryImportIn):
    if not b.confirm: raise HTTPException(400, "confirm=true required")
    if len(b.memory) > 500: raise HTTPException(400, "max 500 entries")
    c = db(); imported = skipped = 0
    for m in b.memory:
        key, value = str(m.get("key", ""))[:100], str(m.get("value", ""))[:4000]
        if not key or is_secret(key + value): skipped += 1; continue
        ex = c.execute("SELECT id FROM memory WHERE key=? AND user_id=?", (key, _uid())).fetchone()
        if ex: c.execute("UPDATE memory SET value=?,updated=? WHERE id=?", (value, now(), ex["id"]))
        else: c.execute("INSERT INTO memory(id,key,value,category,created,updated,user_id) VALUES(?,?,?,?,?,?,?)",
                        (uuid.uuid4().hex[:12], key, value, str(m.get("category", "imported"))[:50],
                         now(), now(), _uid()))
        imported += 1
    c.commit(); c.close(); audit("memory_import", f"{imported}/{len(b.memory)}")
    return {"imported": imported, "skipped_secret_or_empty": skipped}
