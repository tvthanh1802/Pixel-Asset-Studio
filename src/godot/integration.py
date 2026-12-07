"""Read-only Godot dependency triage and explicit missing-sprite planning."""
import hashlib
from pathlib import Path
from src.core.registry import safe_path, validate
from src.processing.design_tools import dependency_report

def audit(reg, project):
    report = dependency_report(reg, project)
    root = Path(report["project"])
    states = {r["id"]:r["status"] for r in reg.rows()}
    for item in report["references"]:
        rel = item["path"]
        state = item["status"]
        if state == "missing":
            try:
                safe_path(rel)
                p = root
                for part in rel.split("/"):
                    p = p / part
                    if p.is_symlink():
                        raise ValueError("Symlink")
                if p.exists() or any(a.exists() and not a.is_dir() for a in p.parents):
                    raise ValueError("Blocked target")
            except ValueError:
                action = "manual"
            else:
                action = {"pending":"create_existing","review":"review_existing",
                          "approved":"export_existing","exported":"export_existing"}.get(states.get(item["sheet"]), "plan")
        else:
            action = "none" if state == "present" else "manual"
        item["action"] = action
    report["action_counts"] = {a:sum(r["action"]==a for r in report["references"])
                               for a in ("none","manual","plan","create_existing","review_existing","export_existing")}
    return report

def build_missing_plan(reg, project, paths, width, height):
    """Return validated specs only; caller explicitly loads them into registry."""
    if type(width) is not int or type(height) is not int or not (1<=width<=512 and 1<=height<=512):
        raise ValueError("Dimensions must be 1–512 pixels")
    report = audit(reg, project)
    allowed = {r["path"] for r in report["references"] if r["action"] == "plan"}
    paths = list(dict.fromkeys(paths))
    if not paths or any(p not in allowed for p in paths):
        raise ValueError("Select only currently missing, unplanned PNG paths")
    return [validate({"id":"gap_"+hashlib.sha256(p.encode()).hexdigest()[:20],
                      "rows":1,"cols":1,"width":width,"height":height,
                      "cells":[{"name":Path(p).stem.replace("_"," ").replace("-"," ").strip() or Path(p).stem,"path":p}]})
            for p in paths]
