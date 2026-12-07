"""Production dashboard and reproducible catalog change reports."""
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from src.core.cell_library import CellLibrary
from src.core.registry import safe_path
from src.quality.acceptance import checked_path,digest

MAX_CATALOG=32*1024*1024
FIELDS=("sheet","index","name","pack","category","status","width","height","sha256")

def overview(reg):
    rows=CellLibrary(reg).select()
    groups=defaultdict(Counter)
    for r in rows:groups[r["pack"]][r["status"]]+=1
    return {"total":len(rows),"counts":dict(Counter(r["status"] for r in rows)),
            "packs":[{"pack":k,"total":sum(v.values()),"counts":dict(v)} for k,v in sorted(groups.items())]}

def snapshot_catalog(reg):
    rows=CellLibrary(reg).select()
    for r in rows:
        r["sha256"]=None
        if r["status"]!="pending":
            try:
                p=checked_path(reg.root,f'review/{r["sheet"]}/{r["index"]:04d}.png')
                if p.is_file():r["sha256"]=digest(p)
            except (OSError,ValueError):pass
    return {"schema":2,"count":len(rows),"assets":rows}

def index_catalog(data):
    if not isinstance(data,dict) or data.get("schema") not in (1,2) or not isinstance(data.get("assets"),list):
        raise ValueError("Invalid catalog schema")
    if data.get("count")!=len(data["assets"]):raise ValueError("Catalog count mismatch")
    out={}
    for row in data["assets"]:
        if not isinstance(row,dict):raise ValueError("Invalid asset")
        path=safe_path(row.get("path"))
        if path in out:raise ValueError("Duplicate path: "+path)
        h=row.get("sha256")
        if data["schema"]==2 and h is not None and (not isinstance(h,str) or not re.fullmatch(r"[0-9a-f]{64}",h)):
            raise ValueError("Invalid SHA-256: "+path)
        out[path]={k:row.get(k) for k in FIELDS}
    return out

def compare_catalogs(old,new):
    a=index_catalog(old);b=index_catalog(new);changes=[]
    for path in sorted(a.keys()|b.keys()):
        if path not in a:state="added";fields=[]
        elif path not in b:state="removed";fields=[]
        else:
            fields=[k for k in FIELDS if k!="sha256" and a[path][k]!=b[path][k]]
            if old["schema"]==new["schema"]==2 and a[path]["sha256"]!=b[path]["sha256"]:fields.append("sha256")
            state="changed" if fields else "unchanged"
        if state!="unchanged":changes.append({"path":path,"state":state,"fields":fields,"before":a.get(path),"after":b.get(path)})
    return {"schema":1,"counts":dict(Counter(r["state"] for r in changes))|{"unchanged":len(a.keys()|b.keys())-len(changes)},
            "content_comparison":old["schema"]==new["schema"]==2,"changes":changes}

def load_catalog(path):
    with Path(path).open("rb") as f:raw=f.read(MAX_CATALOG+1)
    if len(raw)>MAX_CATALOG:raise ValueError("Catalog exceeds 32 MB")
    obj=json.loads(raw);index_catalog(obj);return obj

def save_json(data,path):
    raw=json.dumps(data,ensure_ascii=False,indent=2).encode()
    if len(raw)>MAX_CATALOG:raise ValueError("Report exceeds 32 MB")
    with Path(path).open("xb") as f:f.write(raw)
