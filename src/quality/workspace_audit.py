"""Read-only workspace integrity and asset provenance audit."""
import hashlib,json
from collections import Counter
from pathlib import Path
from src.core.registry import validate
from src.release.updates import file_digest
from PIL import Image

def audit_workspace(reg):
    rows=[];paths=set();ids=set();known=set();counts=Counter()
    has_jobs=reg.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='jobs'").fetchone()
    jobs={}
    if has_jobs:
        for j in reg.db.execute("SELECT j.sheet,j.state,j.attempts,b.provider FROM jobs j JOIN batches b ON j.batch=b.id ORDER BY b.rowid,j.ordinal"):
            jobs.setdefault(j["sheet"],[]).append(dict(state=j["state"],attempts=j["attempts"],provider=j["provider"]))
    for row in reg.rows():
        sid=row["id"];status=row["status"];errors=[];warnings=[];files=[]
        counts[status]+=1
        try:
            spec=validate(json.loads(row["spec"]))
            if sid!=spec["id"]:raise ValueError("Registry ID mismatch")
            known.add(sid)
            if sid.lower() in ids:errors.append("Duplicate sheet ID")
            ids.add(sid.lower())
            for c in spec["cells"]:
                if c["path"] in paths:errors.append("Duplicate output path: "+c["path"])
                paths.add(c["path"])
            folder=reg.root/"review"/sid
            if not folder.resolve().is_relative_to(reg.root) or folder.is_symlink():raise ValueError("Unsafe review folder")
            if status=="pending":
                if folder.exists() and any(folder.iterdir()):warnings.append("Pending sheet has files; inspect before retry")
            else:
                for i,p in enumerate([folder/"atlas.png",*reg.cells(sid)]):
                    if p.is_symlink() or not p.is_file():errors.append("Missing or unsafe: "+p.name);continue
                    try:
                        with Image.open(p) as im:
                            if im.format!="PNG":raise ValueError("Not PNG")
                            if i and im.size!=(spec["width"],spec["height"]):raise ValueError("Wrong dimensions")
                            if not im.convert("RGBA").getchannel("A").getbbox():raise ValueError("Empty image")
                        files.append({"name":p.name,"sha256":file_digest(p)})
                    except Exception as e:errors.append(p.name+": "+str(e))
            if status not in ("pending","review","approved","exported"):errors.append("Unknown status")
        except Exception as e:errors.append(str(e))
        history=jobs.get(sid,[])
        if status=="pending" and any(j["attempts"] for j in history):warnings.append("Previously attempted; inspect provider before retry")
        rows.append({"id":sid,"status":status,"source_digest":row["digest"],"job_history":history,"files":files,"errors":errors,"warnings":warnings})
    review=reg.root/"review"
    orphan=sorted(p.name for p in review.iterdir() if p.name not in known) if review.is_dir() and not review.is_symlink() else []
    integrity=reg.db.execute("PRAGMA quick_check").fetchall()
    db_ok=all(r[0]=="ok" for r in integrity)
    return {"version":1000,"database_ok":db_ok,"counts":dict(counts),"sheets":rows,"orphan_review_entries":orphan,"orphan_jobs":sorted(set(jobs)-known),"passed":db_ok and not orphan and not (set(jobs)-known) and not any(r["errors"] for r in rows)}
