"""Local, read-only production diagnostics. Never expose credentials or job error text."""
import os,sys,shutil
from src import VERSION
from collections import Counter
from pathlib import Path
from src.release.environment import probe
from src.ai.providers import prepare_workflow
from src.core.registry import validate

def preflight(reg,provider,ids,workflow=None,reference=None,key_configured=False):
    ids=list(dict.fromkeys(ids))
    issues=[]
    if not ids:issues.append("No pending sheets")
    if provider not in ("Muse","ComfyUI"):issues.append("Unsupported provider")
    if provider=="Muse" and not key_configured:issues.append("Missing MUSE_GATEWAY_KEY")
    if provider=="ComfyUI" and not workflow:issues.append("Missing API workflow")
    for sid in ids:
        try:
            row,spec=reg.get(sid);validate(spec)
            if spec["id"]!=sid:raise ValueError("Registry ID mismatch")
            if row["status"]!="pending":raise ValueError("Not pending")
            from src.ai.muse_tasks import linked_task
            if provider!="Muse" and linked_task(reg,sid):raise ValueError("Sheet has an existing Muse task; resume Muse or import the result")
            from src.ai.recovery import has_result
            if has_result(reg,sid):raise ValueError("Ảnh đã tải; dùng Khôi phục ảnh đã tải trước khi gửi lại")
            folder=reg.root/"review"/sid
            if (reg.root/"review").is_symlink() or folder.is_symlink() or (folder.exists() and (not folder.is_dir() or any(folder.iterdir()))):
                raise ValueError("Existing review files; inspect before retry")
            if spec.get("reference_digest"):
                if provider!="Muse":raise ValueError("Sheet uses a Muse reference; select Muse")
                from src.ai.references import reference_data
                reference_data(reg.root,spec["reference_digest"])
                if spec.get("layout_digest"):reference_data(reg.root,spec["layout_digest"])
            if provider=="Muse":
                from src.ai.muse_tasks import task_payload
                task_payload(spec,reg.root)
            if provider=="ComfyUI" and workflow:prepare_workflow(workflow,spec,reference)
        except Exception as e:issues.append(f"{sid}: {e}")
    return {"provider":provider,"sheets":len(ids),"issues":issues,"passed":not issues}

def diagnostics(reg,provider,workflow=None,reference=None,check_network=False):
    rows=reg.rows()
    states=Counter(r["status"] for r in rows)
    has_jobs=reg.db.execute("SELECT 1 FROM sqlite_master WHERE name='jobs' AND type='table'").fetchone()
    jobs=[]; batches=[]
    if has_jobs:
        for b in reg.db.execute("SELECT id,provider,created FROM batches ORDER BY rowid DESC LIMIT 50"):
            counts=Counter(r[0] for r in reg.db.execute("SELECT state FROM jobs WHERE batch=?",(b["id"],)))
            batches.append(dict(id=b["id"],provider=b["provider"],created=b["created"],counts=dict(counts)))
        jobs=list(reg.db.execute("SELECT state,attempts FROM jobs"))
    return {"version":VERSION,"python":sys.version.split()[0],"provider":provider,
            "free_disk_bytes":shutil.disk_usage(reg.root).free,
            "database_ok":all(r[0]=="ok" for r in reg.db.execute("PRAGMA quick_check")),
            "sheets":dict(states),"jobs":dict(Counter(r["state"] for r in jobs)),
            "attempts":sum(r["attempts"] for r in jobs),"recent_batches":batches,
            "key_configured":bool(os.environ.get("MUSE_GATEWAY_KEY")),
            "workflow_configured":bool(workflow),"reference_configured":bool(reference),
            "services":probe() if check_network else {}}
