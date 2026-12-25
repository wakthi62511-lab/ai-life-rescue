
"""AI LIFE RESCUE Phase 3 — A-H modules. Zero-cost, honest, preserves Phase1/2.
Image studio = local PIL placeholder art, explicitly NOT AI diffusion.
Video = ffmpeg slideshow of generated frames, not AI video generation."""
import hashlib, io, json, os, re, shutil, sqlite3, subprocess, time, uuid, zipfile
from datetime import datetime, timezone
from pathlib import Path
import requests
from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.environ.get("ALR_DB", ROOT / "ai_life_rescue.db"))
FILES_DIR = ROOT / "workspace_files"; FILES_DIR.mkdir(exist_ok=True)
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
router = APIRouter(tags=["phase3"])
from backend.hardening import uid as _uid, safe_user_path, require_admin, audit, detect_crisis, BACKUP_DIR, validate_backup, get_backup_dir, make_db_backup
_cache = {}

def db():
    c = sqlite3.connect(DB_PATH, timeout=30); c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL"); c.execute("PRAGMA busy_timeout=30000"); c.execute("PRAGMA foreign_keys=ON"); c.execute("PRAGMA synchronous=FULL"); c.execute("PRAGMA foreign_keys=ON"); c.execute("PRAGMA synchronous=FULL"); return c
def now(): return datetime.now(timezone.utc).isoformat()
def log(event, detail=""):
    try:
        c=db(); c.execute("INSERT INTO logs(event,detail,created,user_id) VALUES(?,?,?,?)",(event,str(detail)[:500],now(),_uid())); c.commit(); c.close()
    except Exception: pass
def safe(p,write=False):
    return safe_user_path(p,write=write)

def init_phase3():
    c=db(); c.executescript("""
    CREATE TABLE IF NOT EXISTS agent_messages(id TEXT PRIMARY KEY,from_agent TEXT,to_agent TEXT,content TEXT,task_id TEXT,created TEXT);
    CREATE TABLE IF NOT EXISTS generations(id TEXT PRIMARY KEY,kind TEXT,prompt TEXT,enhanced TEXT,path TEXT,engine TEXT,created TEXT);
    CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY,name TEXT,kind TEXT,data TEXT,created TEXT,updated TEXT);
    CREATE TABLE IF NOT EXISTS voice_history(id TEXT PRIMARY KEY,transcript TEXT,intent TEXT,result TEXT,created TEXT);
    """); c.commit(); c.close()
init_phase3()

# ---------- A Intelligence ----------
class AgentMsg(BaseModel): from_agent:str; to_agent:str; content:str; task_id:str=""
@router.post("/api/agents/message")
def agent_message(b:AgentMsg):
    mid=uuid.uuid4().hex[:12]; c=db()
    c.execute("INSERT INTO agent_messages(id,from_agent,to_agent,content,task_id,created,user_id) VALUES(?,?,?,?,?,?,?)",(mid,b.from_agent,b.to_agent,b.content,b.task_id,now(),_uid())); c.commit(); c.close()
    log("agent_message",f"{b.from_agent}->{b.to_agent}"); return {"ok":True,"id":mid}
@router.get("/api/agents/messages")
def agent_messages(limit:int=50):
    c=db(); rows=[dict(r) for r in c.execute("SELECT * FROM agent_messages WHERE user_id=? ORDER BY created DESC LIMIT ?",(_uid(),limit))]; c.close()
    return {"messages":rows}
class PriorityIn(BaseModel): title:str; description:str=""; urgency:int=3; impact:int=3; effort:int=3
@router.post("/api/tasks/prioritize")
def prioritize(b:PriorityIn):
    for v in (b.urgency,b.impact,b.effort):
        if not 1<=v<=5: raise HTTPException(400,"urgency/impact/effort must be 1-5")
    text=(b.title+" "+b.description).lower()
    bonus=10 if any(k in text for k in ["client","money","sale","urgent","deadline","pay"]) else 0
    score=round(b.urgency*8+b.impact*10+(6-b.effort)*4+bonus,1)  # max ~104
    level="critical" if score>=75 else "high" if score>=55 else "medium" if score>=35 else "low"
    return {"score":score,"level":level,"formula":"urgency*8 + impact*10 + (6-effort)*4 + money/urgent bonus 10",
            "recommendation":"Do now" if level in("critical","high") else "Schedule" if level=="medium" else "Later / drop"}
@router.get("/api/memory/search")
def memory_search(q:str):
    import unicodedata as _ud; q=_ud.normalize("NFC",q); words=[w for w in re.split(r"\s+",q.lower()) if len(w)>1] or [q.lower()]
    c=db(); rows=[dict(r) for r in c.execute("SELECT * FROM memory WHERE user_id=?",(_uid(),))]; c.close()
    scored=[]
    for r in rows:
        hay=(r["key"]+" "+r["value"]+" "+r["category"]).lower()
        s=sum(hay.count(w) for w in words)
        if s: scored.append({**r,"relevance":s})
    return {"query":q,"results":sorted(scored,key=lambda x:-x["relevance"])}
@router.get("/api/history")
def history(limit:int=30):
    c=db(); out={}
    for name,q in [("tasks","SELECT id,title,status,created FROM tasks WHERE user_id=? ORDER BY created DESC LIMIT ?"),
                   ("logs","SELECT event,detail,created FROM logs WHERE user_id=? ORDER BY id DESC LIMIT ?"),
                   ("chat","SELECT role,content,created FROM chat WHERE user_id=? ORDER BY id DESC LIMIT ?"),
                   ("agent_messages","SELECT from_agent,to_agent,content,created FROM agent_messages WHERE user_id=? ORDER BY created DESC LIMIT ?")]:
        try: out[name]=[dict(r) for r in c.execute(q,(_uid(),limit))]
        except Exception: out[name]=[]
    c.close(); return out
class ContextIn(BaseModel): query:str
@router.post("/api/intelligence/context")
def context(b:ContextIn):
    mem=memory_search(b.query)["results"][:5]
    c=db(); tasks=[dict(r) for r in c.execute("SELECT title,status FROM tasks WHERE user_id=? ORDER BY created DESC LIMIT 5",(_uid(),))]; c.close()
    return {"query":b.query,"relevant_memory":mem,"recent_tasks":tasks,
            "decision_support":"Use relevant memory first; if none, research before acting. Sensitive actions need confirm."}

# ---------- B Image/Video Studio (honest local) ----------
def pil_ok():
    try:
        from PIL import Image; return True
    except Exception: return False
@router.get("/api/studio/status")
def studio_status():
    sd_url=os.environ.get("AUTOMATIC1111_URL","")
    sd=False
    if sd_url:
        try: sd=requests.get(sd_url.rstrip("/")+"/sdapi/v1/options",timeout=2).ok
        except Exception: sd=False
    vision=[]
    try:
        r=requests.get(f"{OLLAMA_URL}/api/tags",timeout=2)
        if r.ok: vision=[m["name"] for m in r.json().get("models",[]) if any(k in m["name"].lower() for k in ["llava","vision","moondream"])]
    except Exception: pass
    return {"pil":pil_ok(),"ffmpeg":bool(shutil.which("ffmpeg")),"automatic1111_configured":bool(sd_url),
            "automatic1111_reachable":sd,"ollama_vision_models":vision,
            "honest_note":"AI image uses free no-key providers (best-effort). Built-in art is labelled honestly (NOT AI diffusion). Video = ffmpeg slideshow/editing, not AI video generation."}
class PromptIn(BaseModel): prompt:str; style:str="modern"
@router.post("/api/studio/prompt-enhance")
def prompt_enhance(b:PromptIn):
    return {"original":b.prompt,"enhanced":f"{b.prompt}, {b.style} style, clear subject, balanced composition, high detail, good lighting, no text, no watermark"}
def _art(prompt,width,height,label=""):
    from PIL import Image, ImageDraw, ImageFont
    seed=int(hashlib.sha256(prompt.encode()).hexdigest()[:8],16)
    import random; rng=random.Random(seed)
    img=Image.new("RGB",(width,height)); d=ImageDraw.Draw(img,"RGBA")
    c1=tuple(rng.randint(20,120) for _ in range(3)); c2=tuple(rng.randint(120,240) for _ in range(3))
    for y in range(height):
        t=y/max(height-1,1); d.line([(0,y),(width,y)],fill=tuple(int(c1[i]+(c2[i]-c1[i])*t) for i in range(3)))
    for _ in range(28):
        x,y,r=rng.randint(0,width),rng.randint(0,height),rng.randint(20,140)
        d.ellipse([x-r,y-r,x+r,y+r],fill=(rng.randint(0,255),rng.randint(0,255),rng.randint(0,255),55))
    text=(label or prompt)[:90]
    try: font=ImageFont.load_default(size=max(18,width//28))
    except Exception: font=ImageFont.load_default()
    d.rectangle([20,height-120,width-20,height-20],fill=(0,0,0,150))
    d.multiline_text((36,height-104),text,fill=(255,255,255),font=font)
    return img
class ImageIn(BaseModel): prompt:str; style:str="modern"; width:int=1024; height:int=1024
@router.post("/api/studio/image")
def studio_image(b:ImageIn):
    if not pil_ok(): raise HTTPException(501,"Pillow not installed: pip install Pillow")
    if not (256<=b.width<=2048 and 256<=b.height<=2048): raise HTTPException(400,"width/height 256-2048")
    enh=prompt_enhance(PromptIn(prompt=b.prompt,style=b.style))["enhanced"]
    gid=uuid.uuid4().hex[:12]; rel=f"studio/image-{gid}.png"; f=safe(rel,write=True); f.parent.mkdir(parents=True,exist_ok=True)
    _art(enh,b.width,b.height,b.prompt).save(f)
    c=db(); c.execute("INSERT INTO generations(id,kind,prompt,enhanced,path,engine,created,user_id) VALUES(?,?,?,?,?,?,?,?)",(gid,"image",b.prompt,enh,rel,"local PIL placeholder art (NOT AI diffusion)",now(),_uid())); c.commit(); c.close()
    log("studio_image",rel)
    return {"ok":True,"id":gid,"path":rel,"download":f"/api/files/download?path={rel}","engine":"local PIL placeholder art (NOT AI diffusion)","enhanced_prompt":enh}
class VideoIn(BaseModel): title:str; scenes:list[str]; seconds_per_scene:int=2; width:int=720; height:int=1280
@router.post("/api/studio/video")
def studio_video(b:VideoIn):
    if not b.scenes: raise HTTPException(400,"at least one scene text required")
    if not shutil.which("ffmpeg"):
        return {"ok":False,"blocked":True,"error":"ffmpeg not found. Install free ffmpeg, then retry. No video faked."}
    if not pil_ok(): raise HTTPException(501,"Pillow not installed: pip install Pillow")
    gid=uuid.uuid4().hex[:12]; folder=safe(f"studio/video-{gid}",write=True); folder.mkdir(parents=True,exist_ok=True)
    for i,scene in enumerate(b.scenes):
        _art(scene,b.width,b.height,scene).save(folder/f"frame{i:03d}.png")
    rel=f"studio/video-{gid}.mp4"; out=safe(rel,write=True)
    cmd=["ffmpeg","-y","-framerate",f"1/{max(1,b.seconds_per_scene)}","-i",str(folder/"frame%03d.png"),
         "-c:v","libx264","-pix_fmt","yuv420p","-r","30",str(out)]
    r=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
    if r.returncode!=0 or not out.exists():
        return {"ok":False,"blocked":True,"error":(r.stderr or "ffmpeg failed")[-500:]}
    c=db(); c.execute("INSERT INTO generations(id,kind,prompt,enhanced,path,engine,created,user_id) VALUES(?,?,?,?,?,?,?,?)",(gid,"video",b.title," | ".join(b.scenes),rel,"ffmpeg slideshow (not AI video generation)",now(),_uid())); c.commit(); c.close()
    return {"ok":True,"id":gid,"path":rel,"download":f"/api/files/download?path={rel}","scenes":len(b.scenes),
            "engine":"ffmpeg slideshow of local frames (not AI video generation)"}
@router.get("/api/studio/history")
def studio_history():
    c=db(); rows=[dict(r) for r in c.execute("SELECT * FROM generations WHERE user_id=? ORDER BY created DESC LIMIT 50",(_uid(),))]; c.close()
    return {"generations":rows}

# ---------- C Voice commands ----------
class VoiceIn(BaseModel): transcript:str; confirm:bool=False
@router.post("/api/voice/command")
def voice_command(b:VoiceIn):
    t=b.transcript.strip(); low=t.lower(); intent="unknown"; result=""
    _hit=detect_crisis(t)
    if _hit:
        return {"transcript":t,"intent":"crisis_card","result":_hit['message_bn'] if _hit['language']=='bn' else _hit['message_en'],"needs_confirm":False,"crisis":_hit}
    sensitive=any(k in low for k in ["delete","send email","publish","post to","pay","buy"])
    if sensitive and not b.confirm:
        intent="sensitive_needs_confirm"; result="Sensitive voice action blocked. Repeat with confirm / tap confirm in UI."
    elif low.startswith("create task"):
        title=t[len("create task"):].strip(" :") or "Voice task"; intent="create_task"
        tid=uuid.uuid4().hex[:12]; c=db()
        c.execute("INSERT INTO tasks(id,title,description,status,progress,agent,output,created,updated,user_id) VALUES(?,?,?,?,?,?,?,?,?,?)",(tid,title,"Created by voice command","pending",0,"content","",now(),now(),_uid())); c.commit(); c.close()
        result=f"Task created: {title} ({tid})"
    elif low.startswith("remember"):
        rest=t[len("remember"):].strip(" :"); intent="remember"
        if "=" in rest: k,v=[x.strip() for x in rest.split("=",1)]
        else: k,v="voice-note",rest
        from backend.audit_guard import memory_secret_reason
        _secret = memory_secret_reason(k, v)
        if _secret:
            result = ("Refused: " + _secret + ". OTP/PIN/password/NID "
                      "kokhono memory-te rakha hoy na.")
            vid=uuid.uuid4().hex[:12]; c=db()
            c.execute("INSERT INTO voice_history(id,transcript,intent,result,created,user_id) VALUES(?,?,?,?,?,?)",(vid,t,intent,result,now(),_uid())); c.commit(); c.close()
            return {"transcript":t,"intent":intent,"result":result,"needs_confirm":False}
        c=db(); c.execute("INSERT INTO memory(id,key,value,category,created,updated,user_id) VALUES(?,?,?,?,?,?,?) ON CONFLICT(user_id,key) DO UPDATE SET value=excluded.value,updated=excluded.updated",
            (uuid.uuid4().hex[:12],k,v,"voice",now(),now(),_uid())); c.commit(); c.close(); result=f"Remembered {k}"
    elif any(k in low for k in ["research","search"]):
        intent="research"; result="Open Research page / use Deep research with: "+t
    elif "open" in low:
        intent="navigate"; result="Navigate hint: "+t.replace("open","").strip().title()
    else:
        result="No voice command matched. Try: 'create task ...', 'remember key = value', 'research ...', 'open Tasks'."
    vid=uuid.uuid4().hex[:12]; c=db()
    c.execute("INSERT INTO voice_history(id,transcript,intent,result,created,user_id) VALUES(?,?,?,?,?,?)",(vid,t,intent,result,now(),_uid())); c.commit(); c.close()
    return {"transcript":t,"intent":intent,"result":result,"needs_confirm":intent=="sensitive_needs_confirm"}
@router.get("/api/voice/history")
def voice_history():
    c=db(); rows=[dict(r) for r in c.execute("SELECT * FROM voice_history WHERE user_id=? ORDER BY created DESC LIMIT 50",(_uid(),))]; c.close()
    return {"history":rows,"note":"Speech-to-text/output runs in browser (Web Speech, Chrome/Edge). Local alternative: faster-whisper + Piper (free, separate install)."}

# ---------- D Integrations audit ----------
def _masked(name):
    v=os.environ.get(name,""); return {"set":bool(v),"masked":"***" if v else ""}
@router.get("/api/integrations/audit")
def integrations_audit():
    require_admin()
    return {"integrations":[
      {"name":"Email SMTP","status":"configured" if os.environ.get("SMTP_HOST") else "not configured",
       "credentials_needed":"Env SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD (Gmail App Password), SMTP_FROM. Never stored in DB/UI.",
       "env":{k:_masked(k) for k in ["SMTP_HOST","SMTP_USER","SMTP_PASSWORD","SMTP_FROM"]}},
      {"name":"Social posting","status":"draft queue only","credentials_needed":"Official platform API app + token (Meta/X/etc). Posting honestly blocked until connected."},
      {"name":"MCP","status":"registry ready","credentials_needed":"Install a real MCP server command; execution permission + confirm gated."},
      {"name":"Browser Playwright","status":"see /api/browser/status","credentials_needed":"Free Chromium download: python -m playwright install chromium"},
      {"name":"Files","status":"sandboxed workspace_files","credentials_needed":"none"},
      {"name":"Scheduler","status":"background thread + recovery","credentials_needed":"none"},
      {"name":"Ollama","status":"see /api/models","credentials_needed":"Free local install + model pull; no key."},
      {"name":"Stable Diffusion A1111","status":"configured" if os.environ.get("AUTOMATIC1111_URL") else "not configured",
       "credentials_needed":"Optional local A1111 URL in env AUTOMATIC1111_URL."}]}
class CheckIn(BaseModel): name:str
@router.post("/api/integrations/check")
def integrations_check(b:CheckIn):
    audit={i["name"].lower():i for i in integrations_audit()["integrations"]}
    item=audit.get(b.name.lower())
    if not item: raise HTTPException(404,"unknown integration; see /api/integrations/audit")
    return {"name":item["name"],"status":item["status"],"credentials_needed":item["credentials_needed"],"checked_at":now()}

# ---------- E Builder projects/templates/validate ----------
@router.get("/api/builder/templates-v2")
def templates_v2():
    def blocks(hero,feats,cta): return [{"type":"hero","heading":hero,"text":"Welcome — we help customers every day.","button":"Contact us"},
        {"type":"features","heading":"Why us","text":feats},{"type":"cta","heading":cta,"text":"Get in touch today.","button":"Start"},
        {"type":"footer","heading":"","text":"© Your Business"}]
    return {"templates":[
      {"id":"cleaning","name":"Cleaning company","blocks":blocks("Spotless homes, zero stress","Deep clean\nRegular clean\nMove-out clean","Book your clean")},
      {"id":"dental","name":"Dental clinic","blocks":blocks("Healthy smiles, gentle care","Checkup\nImplants\nWhitening","Book appointment")},
      {"id":"shop","name":"Small shop","blocks":blocks("Quality products, fair prices","New arrivals\nBest sellers\nFast delivery","Shop now")},
      {"id":"portfolio","name":"Portfolio","blocks":blocks("I build useful things","Projects\nSkills\nTestimonials","Hire me")}],
      "responsive":"Generated sites use viewport + auto-fit grid (mobile/desktop)."}
class ProjectIn(BaseModel): name:str; kind:str="website"; data:dict={}
@router.get("/api/projects")
def list_projects():
    c=db(); rows=[dict(r) for r in c.execute("SELECT * FROM projects WHERE user_id=? ORDER BY updated DESC",(_uid(),))]; c.close(); return {"projects":rows}
@router.post("/api/projects")
def create_project(b:ProjectIn):
    pid=uuid.uuid4().hex[:12]; c=db()
    c.execute("INSERT INTO projects(id,name,kind,data,created,updated,user_id) VALUES(?,?,?,?,?,?,?)",(pid,b.name,b.kind,json.dumps(b.data),now(),now(),_uid())); c.commit(); c.close()
    return {"ok":True,"id":pid}
@router.patch("/api/projects/{pid}")
def update_project(pid:str,b:ProjectIn):
    c=db(); r=c.execute("SELECT id FROM projects WHERE id=? AND user_id=?",(pid,_uid())).fetchone()
    if not r: raise HTTPException(404,"project not found")
    c.execute("UPDATE projects SET name=?,kind=?,data=?,updated=? WHERE id=? AND user_id=?",(b.name,b.kind,json.dumps(b.data),now(),pid,_uid())); c.commit(); c.close()
    return {"ok":True}
@router.delete("/api/projects/{pid}")
def delete_project(pid:str,confirm:bool=False):
    if not confirm: raise HTTPException(400,"Sensitive action: pass ?confirm=true")
    c=db(); c.execute("DELETE FROM projects WHERE id=? AND user_id=?",(pid,_uid())); c.commit(); c.close(); return {"ok":True}
@router.get("/api/projects/{pid}/export")
def export_project(pid:str):
    c=db(); r=c.execute("SELECT * FROM projects WHERE id=? AND user_id=?",(pid,_uid())).fetchone(); c.close()
    if not r: raise HTTPException(404,"project not found")
    rel=f"exports/project-{pid}.zip"; f=safe(rel,write=True); f.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(f,"w",zipfile.ZIP_DEFLATED) as z:
        z.writestr("project.json",json.dumps(dict(r),indent=2))
        z.writestr("README.md",f"# {r['name']}\nKind: {r['kind']}\nExported by AI LIFE RESCUE.\n")
    return FileResponse(f,filename=f.name)
class ValidateIn(BaseModel): kind:str="python"; code:str=""
@router.post("/api/builder/validate")
def validate_app(b:ValidateIn):
    issues=[]
    if b.kind=="python":
        try: compile(b.code,"<app>","exec")
        except SyntaxError as e: issues.append(f"SyntaxError line {e.lineno}: {e.msg}")
        if "TODO" in b.code: issues.append("Contains TODO placeholder")
    elif b.kind=="html":
        for tag in ["<html","<head","<body"]:
            if tag not in b.code.lower(): issues.append(f"Missing {tag}")
        if "viewport" not in b.code.lower(): issues.append("Missing responsive viewport meta")
    else: raise HTTPException(400,"kind must be python|html")
    return {"valid":not issues,"issues":issues}

# ---------- F Security / backup / upload ----------
PERM_INFO={"browser_read":("Read web pages","low"),"browser_action":("Click/fill/submit in browser","high"),
 "computer_control":("Allowlisted computer commands","high"),"email_send":("Send email via SMTP","high"),
 "social_post":("Publish social posts","high"),"mcp_execute":("Run MCP server tools","high")}
@router.get("/api/security/matrix")
def security_matrix():
    require_admin(); c=db()
    try: rows={r["key"]:r["enabled"] for r in c.execute("SELECT * FROM permissions")}
    except Exception: rows={}
    c.close()
    return {"permissions":[{"key":k,"description":v[0],"risk":v[1],"enabled":bool(rows.get(k,0))} for k,v in PERM_INFO.items()],
            "credentials":"Env-only, masked in API, never stored in DB/settings.",
            "env_masked":{k:_masked(k) for k in ["SMTP_PASSWORD","OPENAI_API_KEY","AUTOMATIC1111_URL"]}}
ALLOWED_UPLOAD={".txt",".md",".csv",".pdf",".png",".jpg",".jpeg",".json",".html"}
@router.post("/api/files/upload")
async def upload_file(file:UploadFile=File(...)):
    ext=Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_UPLOAD: raise HTTPException(400,f"File type {ext} not allowed. Allowed: {sorted(ALLOWED_UPLOAD)}")
    raw=await file.read(5*1024*1024+1)
    if len(raw)>5*1024*1024: raise HTTPException(400,"File too large (max 5MB)")
    name=re.sub(r"[^A-Za-z0-9_.-]+","-",Path(file.filename).name)
    rel=f"uploads/{uuid.uuid4().hex[:8]}-{name}"; f=safe(rel,write=True); f.parent.mkdir(parents=True,exist_ok=True); f.write_bytes(raw)
    log("file_upload",rel); return {"ok":True,"path":rel,"size":len(raw)}
@router.get("/api/audit/logs")
def audit_logs(event:str="",limit:int=100):
    limit=max(1,min(int(limit),500))
    c=db()
    if event: rows=[dict(r) for r in c.execute("SELECT * FROM logs WHERE user_id=? AND event LIKE ? ORDER BY id DESC LIMIT ?",(_uid(),f"%{event}%",limit))]
    else: rows=[dict(r) for r in c.execute("SELECT * FROM logs WHERE user_id=? ORDER BY id DESC LIMIT ?",(_uid(),limit))]
    c.close(); return {"logs":rows}
@router.post("/api/backup")
def backup():
    require_admin(); bd=get_backup_dir()
    f=bd/f"backup-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}.db"
    make_db_backup(f)
    validate_backup(f); audit("backup",f.name)
    return {"ok":True,"path":f.name,"size":f.stat().st_size,
            "note":"Stored outside workspace; admin restore via /api/admin/backup/restore. Not downloadable."}
class RestoreIn(BaseModel): path:str; confirm:bool=False
@router.post("/api/backup/restore")
def restore(b:RestoreIn):
    # Delegates to hardened admin restore (validation + escalation guard + rollback).
    from backend.hardening import secure_restore, SecureRestoreIn
    return secure_restore(SecureRestoreIn(file=b.path, confirm=b.confirm))

# ---------- H Performance ----------
@router.get("/api/system/performance")
def performance():
    require_admin(); t0=time.time(); c=db()
    counts={t:c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ["tasks","memory","logs","chat"] if True}
    c.close()
    return {"db_path":str(DB_PATH),"db_size_bytes":DB_PATH.stat().st_size if DB_PATH.exists() else 0,
            "counts":counts,"cache_entries":len(_cache),"check_ms":round((time.time()-t0)*1000,2),
            "note":"Duplicate guard + cached Ollama status + retry/backoff in rescue fetch; loading indicators in UI."}
@router.get("/api/system/ollama-cached")
def ollama_cached():
    hit=_cache.get("ollama")
    if hit and time.time()-hit[0]<15: return {**hit[1],"cached":True}
    try:
        r=requests.get(f"{OLLAMA_URL}/api/tags",timeout=2)
        data={"available":r.ok,"models":[m["name"] for m in r.json().get("models",[])] if r.ok else []}
    except Exception as e: data={"available":False,"models":[],"error":str(e)[:150]}
    _cache["ollama"]=(time.time(),data); return {**data,"cached":False}
class GuardedTaskIn(BaseModel): title:str; description:str=""
@router.post("/api/tasks/guarded")
def guarded_task(b:GuardedTaskIn):
    c=db(); dup=c.execute("SELECT id FROM tasks WHERE user_id=? AND lower(title)=lower(?) AND status IN ('pending','running')",(_uid(),b.title)).fetchone()
    if dup: c.close(); return {"ok":False,"duplicate":True,"existing_id":dup["id"],"message":"Same pending/running task exists — duplicate prevented."}
    tid=uuid.uuid4().hex[:12]
    c.execute("INSERT INTO tasks(id,title,description,status,progress,agent,output,created,updated,user_id) VALUES(?,?,?,?,?,?,?,?,?,?)",(tid,b.title,b.description,"pending",0,"content","",now(),now(),_uid())); c.commit(); c.close()
    return {"ok":True,"duplicate":False,"id":tid}
