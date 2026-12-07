"""Verified release comparison and non-destructive Godot update staging."""
import hashlib,json,re,zipfile,tempfile,shutil
from pathlib import Path
from production_v20 import verify_bundle
from studio import safe_path

METADATA=re.compile(r"assets/sprites/generated/metadata/[a-z0-9_-]+\.(?:json|tres)\Z")
CHECKS=("windows_ui","windows_exe","godot_import","godot_scene","muse_live","comfy_live","backup_restore")

def asset_entries(manifest):
    entries={}
    for name,info in manifest["files"].items():
        if name=="release-report.json":continue
        if not METADATA.fullmatch(name):safe_path(name)
        if name.casefold() in entries:raise ValueError("Duplicate case-insensitive asset path")
        entries[name.casefold()]=(name,info)
    return {name:info for name,info in entries.values()}

def compare_releases(old,new):
    a=verify_bundle(old);b=verify_bundle(new)
    x,y=asset_entries(a),asset_entries(b)
    return {"old":a["release"],"new":b["release"],
            "added":sorted(y.keys()-x.keys()),"removed":sorted(x.keys()-y.keys()),
            "changed":sorted(k for k in x.keys()&y.keys() if x[k]!=y[k]),
            "unchanged":sorted(k for k in x.keys()&y.keys() if x[k]==y[k])}

def file_digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        while chunk:=f.read(1024*1024):h.update(chunk)
    return h.hexdigest()

def inspect_update(bundle,project):
    root=Path(project).resolve()
    if not (root/"project.godot").is_file():raise ValueError("Select Godot project root")
    m=verify_bundle(bundle);rows=[]
    for name,info in sorted(asset_entries(m).items()):
        dst=root/name
        if not dst.resolve().is_relative_to(root) or any(p.is_symlink() for p in (dst,*dst.parents) if p!=root and p.is_relative_to(root)):
            state="unsafe"
        elif not dst.exists():state="new"
        elif not dst.is_file():state="conflict"
        else:state="identical" if file_digest(dst)==info["sha256"] else "conflict"
        rows.append({"path":name,"state":state,"sha256":info["sha256"]})
    return {"release":m["release"],"project":str(root),"files":rows,
            "counts":{s:sum(r["state"]==s for r in rows) for s in ("new","identical","conflict","unsafe")}}

def stage_update(bundle,project,dest):
    """Stage new files only, never write to the game or replace existing assets."""
    dest=Path(dest).resolve();root=Path(project).resolve()
    if dest.is_relative_to(root):raise ValueError("Stage outside Godot project")
    if dest.exists():raise FileExistsError(str(dest))
    # Keep the same open archive throughout verification and staging.
    with open(bundle,"rb") as src:
        report=inspect_update(src,root)
        if report["counts"]["unsafe"]:raise ValueError("Unsafe destination")
        dest.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            staged=Path(tmp)/"stage";staged.mkdir()
            with zipfile.ZipFile(src) as z:
                for row in report["files"]:
                    if row["state"]!="new":continue
                    p=staged/row["path"];p.parent.mkdir(parents=True,exist_ok=True)
                    with z.open(row["path"]) as inp,p.open("xb") as out:shutil.copyfileobj(inp,out)
                    if file_digest(p)!=row["sha256"]:raise ValueError("Checksum mismatch during staging")
            (staged/"update-report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
            # Exclusive destination reservation: never replace another staging directory.
            dest.mkdir()
            try:
                for p in staged.iterdir():p.rename(dest/p.name)
            except Exception:
                # Preserve partial staging for inspection; no project files touched.
                raise
    return report

def acceptance(checks):
    if set(checks)!=set(CHECKS) or any(v not in ("pass","fail","not_run") for v in checks.values()):raise ValueError("Invalid acceptance checklist")
    return {"version":30,"checks":dict(checks),"all_confirmed":all(v=="pass" for v in checks.values()),"source":"manual user confirmation"}
