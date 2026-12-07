"""Bounded production planning; no network calls or automatic retries."""
from collections import Counter
from src.core.asset_index import AssetIndex
from src.core.operations import Queue

def production_plan(reg,query="",pack=None,category=None,limit=10,order="registry"):
    if type(limit) is not int or not 1<=limit<=100:raise ValueError("Batch size must be 1–100")
    if order not in ("registry","small","large"):raise ValueError("Invalid order")
    idx=AssetIndex(reg);tokens=query.casefold().split()
    rows=[r for r in idx.rows if (pack is None or r["pack"]==pack) and (category is None or r["category"]==category) and all(t in r["search"] for t in tokens)]
    q=Queue(reg)
    # Never silently resubmit a sheet that may already have been sent.
    attempted={r[0] for r in q.db.execute("SELECT DISTINCT sheet FROM jobs WHERE attempts>0 OR state IN ('running','uncertain','error')")}
    eligible=[r for r in rows if r["status"]=="pending" and r["id"] not in attempted]
    if order!="registry":eligible.sort(key=lambda r:r["cells"],reverse=order=="large")
    chosen=eligible[:limit];counts=Counter()
    for r in rows:counts[r["status"]]+=r["cells"]
    return {"matched":len(rows),"eligible":len(eligible),"deferred_attempted":sum(r["status"]=="pending" and r["id"] in attempted for r in rows),"requests":len(chosen),"cells":sum(r["cells"] for r in chosen),"counts":dict(counts),"ids":[r["id"] for r in chosen],"rows":[{k:v for k,v in r.items() if k!="search"} for r in chosen]}
