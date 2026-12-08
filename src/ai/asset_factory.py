"""Bulk original asset planning, deterministic filenames and bounded queue preparation."""
import hashlib
import json
import re
from src.core.registry import validate
from src.ai.provider_assets import provider_prompt

CATEGORIES={"item":(32,32),"icon":(32,32),"prop":(32,32),"environment":(64,64),"building":(64,64),"character":(16,32),"portrait":(96,96),"tile":(16,16)}

def compile_list(text,pack,category,style,grid=1,premium=False):
    if not re.fullmatch(r"[a-z0-9_-]{1,28}",pack):raise ValueError("Pack ID: lowercase ASCII, 1–28")
    if category not in CATEGORIES or type(grid)!=int or grid not in (1,2,3,4):raise ValueError("Invalid category or grid")
    if not 1<=len(style.strip())<=4000:raise ValueError("Style required, max 4000 characters")
    if len(text)>500_000:raise ValueError("List too large")
    entries=[];ids=set()
    for line_no,line in enumerate(text.splitlines(),1):
        if not line.strip() or line.lstrip().startswith("#"):continue
        name,sep,description=line.partition("|")
        name=name.strip();description=description.strip()
        if not sep or not re.fullmatch(r"[a-z0-9_-]{1,48}",name) or not 1<=len(description)<=400:
            raise ValueError(f"Line {line_no}: expected asset_id | description")
        if name in ids:raise ValueError(f"Line {line_no}: duplicate ID {name}")
        ids.add(name);entries.append((name,description))
    if not 1<=len(entries)<=5000:raise ValueError("Choose 1–5000 assets")
    w,h=CATEGORIES[category];specs=[]
    # Full square atlases; remainder uses one-image jobs, never fake padding cells.
    i=0
    while i<len(entries):
        n=grid if len(entries)-i>=grid*grid else 1
        group=entries[i:i+n*n];i+=n*n
        sid="ai_"+pack+"_"+hashlib.sha256(json.dumps([category,[x[0] for x in group]],ensure_ascii=False).encode()).hexdigest()[:24]
        cells=[{"name":desc,"path":f"assets/{'tilesets' if category=='tile' else 'sprites'}/generated/{pack}/{category}/{name}.png"} for name,desc in group]
        specs.append(validate({"id":sid,"pack":pack,"category":category,"rows":n,"cols":n,"width":w,"height":h,"style":style.strip(),"cells":cells,**({"prompt_version":4000} if premium else {})}))
    return specs

def inspect_plan(reg,specs,provider):
    existing={r["id"]:r for r in reg.rows()}
    paths={c["path"]:r["id"] for r in existing.values() for c in json.loads(r["spec"])["cells"]}
    rows=[]
    for spec in specs:
        sid=spec["id"];old=existing.get(sid)
        if old:state=old["status"] if json.loads(old["spec"])==spec else "conflict"
        else:state="conflict" if any(c["path"] in paths for c in spec["cells"]) else "new"
        rows.append({"id":sid,"state":state,"cells":len(spec["cells"]),"prompt":provider_prompt(spec,provider),"paths":[c["path"] for c in spec["cells"]],**({k:spec[k] for k in ("reference_digest","layout_digest") if k in spec})})
    return rows

def register_plan(reg,specs,provider):
    rows=inspect_plan(reg,specs,provider)
    if any(r["state"]=="conflict" for r in rows):raise ValueError("Conflicting IDs or output paths; change pack or resolve existing plan")
    reg.load_plan([s for s,r in zip(specs,rows) if r["state"]=="new"])
    return rows

def next_batch(reg,ids,limit):
    if type(limit)!=int or not 1<=limit<=100:raise ValueError("Batch size 1–100")
    from src.core.operations import Queue
    q=Queue(reg)
    latest=q.latest()
    if latest and q.remaining(latest["id"]):
        raise ValueError("Finish or resolve the latest batch with Resume before creating another")
    known={r[0] for r in q.db.execute("SELECT DISTINCT sheet FROM jobs")}
    return [sid for sid in dict.fromkeys(ids) if sid not in known and reg.get(sid)[0]["status"]=="pending"][:limit]
