"""Production readiness report; explicit manual checks, no automatic certification."""
import json
from pathlib import Path
from src.quality.workspace_audit import audit_workspace
from src.release.bundle import gate,release_bundle
from src.release.updates import CHECKS,acceptance,asset_entries
from datetime import datetime,timezone

def readiness_report(reg,pack=None,project=None,checks=None):
    health=audit_workspace(reg)
    quality=gate(reg,pack,project)
    manual=acceptance(dict.fromkeys(CHECKS,"not_run") if checks is None else checks)
    selected={r["id"] for r in quality["sheets"]}
    warnings=[{"id":r["id"],"warnings":r["warnings"]} for r in health["sheets"] if r["id"] in selected and r["warnings"]]
    local=health["passed"] and quality["passed"]
    return {"version":1010,"created":datetime.now(timezone.utc).isoformat(),"pack":pack,
            "workspace":health,"quality":quality,"manual":manual,"warnings":warnings,
            "local_pass":local,"release_ready":local and bool(project) and manual["all_confirmed"] and not warnings}

def prepare_release(reg,dest,version,pack=None,project=None):
    report=readiness_report(reg,pack,project)
    if not report["local_pass"] or report["warnings"]:raise ValueError("Workspace or release gate blocked; inspect report")
    # RC bundle: manual acceptance is deliberately separate from packaging.
    manifest=release_bundle(reg,dest,version,pack,project)
    return {"manifest":manifest,"readiness":report}

def write_report(report,path):
    with Path(path).open("x",encoding="utf-8") as f:json.dump(report,f,ensure_ascii=False,indent=2)
