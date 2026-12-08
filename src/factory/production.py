"""Read-only production overview; explicit actions use the existing queue."""
import json
from collections import Counter
from src.ai.recovery import has_result
from src.ai.muse_tasks import linked_task
from src.core.operations import Queue


def production_state(reg):
    result=[]
    q=Queue(reg)
    known={r[0] for r in q.db.execute("SELECT DISTINCT sheet FROM jobs")}
    for row in reg.rows():
        spec=json.loads(row["spec"])
        sid=row["id"];status=row["status"]
        if status=="pending":
            action="recover" if has_result(reg,sid) else "resume" if sid in known else "create"
        elif status=="review":
            action="repair" if spec.get("repair_of") else "review"
        elif status in ("approved","exported"):
            action="export" if status=="approved" else "exported"
        else:action="blocked"
        link=linked_task(reg,sid)
        result.append(dict(id=sid,category=spec.get("category",""),cells=len(spec["cells"]),status=status,action=action,muse_state=link["state"] if link else ""))
    return {"rows":result,"counts":dict(Counter(r["action"] for r in result))}


def new_jobs(reg,selected,limit=10):
    if type(limit) is not int or not 1<=limit<=100:raise ValueError("Limit 1–100")
    q=Queue(reg)
    latest=q.latest()
    if latest and q.remaining(latest["id"]):
        raise ValueError("Finish or resolve the existing queue first")
    allowed={r["id"] for r in production_state(reg)["rows"] if r["action"]=="create"}
    ids=list(dict.fromkeys(selected))
    if not ids or not set(ids)<=allowed:
        raise ValueError("Select only new pending jobs")
    return ids[:limit]
