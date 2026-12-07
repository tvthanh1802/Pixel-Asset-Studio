"""Dependency-driven production priorities for large Godot projects."""
from collections import defaultdict, Counter
from pathlib import PurePosixPath
from src.godot.integration import audit

def schedule(reg, project, area=None, limit=25):
    """Read-only snapshot: never send requests or reserve jobs.

    Areas are source-file parent directories, not inferred game maps.
    Shared assets count once in totals and once per referencing area.
    """
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("Batch size must be 1–100")
    report = audit(reg, project)
    groups = defaultdict(list)
    for item in report["references"]:
        for folder in sorted({str(PurePosixPath(p).parent) for p in item["referenced_by"]}):
            groups[folder].append(item)
    if area is not None and area not in groups:
        raise ValueError("Unknown source directory")
    refs = report["references"] if area is None else groups[area]
    rows = {r["id"]: r for r in reg.rows()}
    # Check whether queue tables exist without creating them during reporting.
    exists = reg.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='jobs'").fetchone()
    scheduled = {r[0] for r in reg.db.execute("SELECT DISTINCT sheet FROM jobs")} if exists else set()
    by_sheet = defaultdict(list)
    for item in refs:
        if item["action"] == "create_existing" and item["sheet"]:
            by_sheet[item["sheet"]].append(item)
    candidates = []
    for sid, items in by_sheet.items():
        if sid in scheduled or rows[sid]["status"] != "pending":
            continue
        users = sorted({p for item in items for p in item["referenced_by"]
                        if area is None or str(PurePosixPath(p).parent) == area})
        _, spec = reg.get(sid)
        candidates.append(dict(id=sid, missing=len(items), sources=len(users), cells=len(spec["cells"]),
                               paths=sorted(item["path"] for item in items)))
    candidates.sort(key=lambda r:(-r["sources"],-r["missing"],r["id"]))
    def counts(items):
        return dict(total=len(items), present=sum(r["status"]=="present" for r in items),
                    missing=sum(r["status"]=="missing" for r in items),
                    actions=dict(Counter(r["action"] for r in items)))
    return dict(project=report["project"], area=area, totals=counts(refs),
                areas=[dict(area=k,**counts(v)) for k,v in sorted(groups.items())],
                eligible=len(candidates), deferred=sum(s in scheduled for s in by_sheet),
                batch=candidates[:limit], skipped=report["skipped"])
