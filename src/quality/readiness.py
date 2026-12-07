"""Production readiness dashboard, using the existing static acceptance pipeline."""
from collections import Counter, defaultdict
from pathlib import Path
from src.quality.acceptance import checked_path
from src.quality.acceptance import acceptance_report
from src.core.catalog import overview

def readiness(reg,project):
    report=acceptance_report(reg,project)
    groups=defaultdict(list)
    for item in report["records"]:
        if item["sheet"]:groups[item["sheet"]].append(item)
    rows=[]
    for row in reg.rows():
        sid=row["id"];_,spec=reg.get(sid)
        issues=[r for r in groups[sid] if r["state"] not in ("match","missing","unfinished","reference_missing")]
        missing=sum(r["state"]=="missing" for r in groups[sid])
        status=row["status"]
        if issues:action="blocked"
        elif status=="pending":action="generate"
        elif status=="review":action="review"
        elif status in ("approved","exported"):action="export" if missing else "installed"
        else:action="blocked"
        rows.append(dict(id=sid,pack=spec.get("pack",""),cells=len(spec["cells"]),status=status,action=action,missing=missing,issues=issues))
    return {"version":"V1000.0 RC","progress":overview(reg),"actions":dict(Counter(r["action"] for r in rows)),
            "sheets":rows,"acceptance":report,"runtime_verified":False}

def eligible_ids(report):
    return [r["id"] for r in report["sheets"] if r["action"]=="export"]

def export_selected(reg,project,ids):
    ids=list(dict.fromkeys(ids))
    if not ids:raise ValueError("Select sheets to export")
    allowed=set(eligible_ids(readiness(reg,project)))
    if not set(ids)<=allowed:raise ValueError("Sheet no longer eligible; refresh report")
    root=Path(project).resolve()
    for sid in ids:
        outputs,extras=reg.export_preflight(sid,project)
        _,spec=reg.get(sid)
        for cell in spec["cells"]:checked_path(root,cell["path"])
        base="assets/sprites/generated/metadata/"+sid.lower()
        checked_path(root,base+".json")
        if spec.get("category") in ("animation","tileset"):checked_path(root,base+".tres")
        for dst in [p for _,p in outputs]+[p for p,_ in extras]:
            if any(a.exists() and not a.is_dir() for a in dst.parents):raise ValueError("Blocked parent: "+str(dst))
    done=[]
    for sid in ids:
        reg.export(sid,project);done.append(sid)
    return done
