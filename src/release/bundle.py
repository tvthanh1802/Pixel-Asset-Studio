"""Release gate, catalog search and streaming verified release archives."""
import csv,hashlib,json,re,stat,zipfile,tempfile,shutil
from collections import Counter
from pathlib import Path
from src.core.registry import safe_path
from src.godot.export import sprite_frames
from src.godot.world import tileset_resource

def catalog(reg,query="",pack=None,status=None):
    query=query.casefold().strip()
    for row in reg.rows():
        s=json.loads(row["spec"])
        if pack is not None and s.get("pack","")!=pack:continue
        if status and row["status"]!=status:continue
        if query not in " ".join([row["id"],s.get("pack",""),s.get("category",""),*(c["name"] for c in s["cells"])]).casefold():continue
        yield {"id":row["id"],"pack":s.get("pack",""),"category":s.get("category","sprite"),"status":row["status"],"cells":len(s["cells"])}

def gate(reg,pack=None,project=None):
    rows=[];counts=Counter();paths=set();ids=set()
    for item in catalog(reg,pack=pack):
        sid=item["id"];_,spec=reg.get(sid);errors=[]
        if item["status"] not in ("approved","exported"):errors.append("Not approved")
        if sid.lower() in ids:errors.append("Duplicate sheet ID")
        ids.add(sid.lower())
        for c in spec["cells"]:
            p=safe_path(c["path"])
            if p in paths:errors.append("Duplicate path: "+p)
            paths.add(p)
        if not errors:
            try:
                if project:reg.export_preflight(sid,project)
                else:
                    reg.check(sid)
                    if spec.get("category")=="animation":sprite_frames(spec)
                    if spec.get("category")=="tileset":tileset_resource(spec)
            except Exception as e:errors.append(str(e))
        counts[item["status"]]+=item["cells"]
        rows.append({**item,"errors":errors})
    return {"version":20,"pack":pack,"destination_checked":bool(project),"passed":bool(rows) and not any(r["errors"] for r in rows),"sheets":rows,"cells_by_status":dict(counts)}

def write_catalog(reg,dest,query="",pack=None,status=None):
    with Path(dest).open("x",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=["id","pack","category","status","cells"]);w.writeheader();w.writerows(catalog(reg,query,pack,status))

def release_bundle(reg,dest,version,pack=None,project=None):
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,48}",version):raise ValueError("Invalid release version")
    report=gate(reg,pack,project)
    if not report["passed"]:raise ValueError("Release gate failed: all selected sheets must pass")
    dest=Path(dest)
    if dest.exists():raise FileExistsError(str(dest))
    files={}
    with tempfile.TemporaryFile() as staged:
        with zipfile.ZipFile(staged,"w",zipfile.ZIP_DEFLATED) as z:
            def add(name,data):
                if name in files:raise ValueError("Duplicate archive entry")
                files[name]={"sha256":hashlib.sha256(data).hexdigest(),"bytes":len(data)}
                z.writestr(name,data)
            for item in report["sheets"]:
                sid=item["id"];_,s=reg.get(sid)
                for c,p in zip(s["cells"],reg.cells(sid)):add(safe_path(c["path"]),p.read_bytes())
                stem="assets/sprites/generated/metadata/"+sid.lower()
                add(stem+".json",json.dumps(reg.manifest(sid),ensure_ascii=False,indent=2).encode())
                if s.get("category")=="animation":add(stem+".tres",sprite_frames(s).encode())
                if s.get("category")=="tileset":add(stem+".tres",tileset_resource(s).encode())
            add("release-report.json",json.dumps(report,ensure_ascii=False,indent=2).encode())
            manifest={"schema":1,"release":version,"files":files}
            z.writestr("release-manifest.json",json.dumps(manifest,indent=2))
        staged.seek(0);verify_bundle(staged);staged.seek(0)
        with dest.open("xb") as out:shutil.copyfileobj(staged,out)
    return manifest

def verify_bundle(source):
    """Verify content and safe names without extracting or trusting manifest paths."""
    with zipfile.ZipFile(source) as z:
        infos=z.infolist();names=[i.filename for i in infos]
        if len(names)!=len(set(names)) or sum(i.file_size for i in infos)>4*1024**3:raise ValueError("Duplicate or oversized archive")
        for i in infos:
            n=i.filename
            if any(p in ("",".","..") for p in n.split("/")) or "\\" in n or ":" in n or stat.S_ISLNK(i.external_attr>>16):raise ValueError("Unsafe archive entry")
        if z.getinfo("release-manifest.json").file_size>32*1024**2:raise ValueError("Manifest too large")
        m=json.loads(z.read("release-manifest.json"))
        if m.get("schema")!=1 or set(names)!=set(m["files"])|{"release-manifest.json"} or "release-report.json" not in m["files"]:raise ValueError("Invalid manifest")
        for n,expected in m["files"].items():
            if n=="release-manifest.json":raise ValueError("Invalid manifest")
            h=hashlib.sha256();size=0
            with z.open(n) as f:
                while chunk:=f.read(1024*1024):h.update(chunk);size+=len(chunk)
            if h.hexdigest()!=expected["sha256"] or size!=expected["bytes"]:raise ValueError("Checksum mismatch: "+n)
        return m
