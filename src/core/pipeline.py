"""Project workspace isolation and verified, non-overwriting asset package export."""
import json,hashlib,zipfile,tempfile
from pathlib import Path
from src.factory.packs import key
from src.core.registry import safe_path
from src.godot.export import sprite_frames
from src.godot.world import tileset_resource

def workspace_path(base,project="default"):
    base=Path(base).resolve()
    key(project)
    root=base/"workspace" if project=="default" else base/"projects"/project
    if root.resolve()!=root or not root.resolve().is_relative_to(base):raise ValueError("Unsafe workspace")
    return root

def project_names(base):
    folder=Path(base)/"projects"
    return ["default",*sorted(p.name for p in folder.iterdir() if p.is_dir() and p.name!="default" and not p.is_symlink())] if folder.exists() else ["default"]

def package_assets(reg,dest,pack=None):
    """Export approved/exported assets to new ZIP; preserve status and original files."""
    dest=Path(dest)
    if dest.exists():raise FileExistsError(str(dest))
    entries={};sheets=[]
    def add(path,data):
        if path in entries:raise ValueError("Duplicate package path: "+path)
        entries[path]=data
    for row in reg.rows():
        if row["status"] not in ("approved","exported"):continue
        _,spec=reg.get(row["id"])
        if pack and spec.get("pack")!=pack:continue
        reg.check(row["id"])
        for c,p in zip(spec["cells"],reg.cells(row["id"])):add(safe_path(c["path"]),p.read_bytes())
        stem="assets/sprites/generated/metadata/"+row["id"].lower()
        add(stem+".json",json.dumps(reg.manifest(row["id"]),ensure_ascii=False,indent=2).encode())
        if spec.get("category")=="animation":add(stem+".tres",sprite_frames(spec).encode())
        if spec.get("category")=="tileset":add(stem+".tres",tileset_resource(spec).encode())
        sheets.append({"id":row["id"],"pack":spec.get("pack"),"cells":len(spec["cells"])})
    if not sheets:raise ValueError("No approved assets")
    manifest={"version":1,"sheets":sheets,"files":[{"path":p,"sha256":hashlib.sha256(data).hexdigest(),"bytes":len(data)} for p,data in sorted(entries.items())]}
    add("asset-package.json",json.dumps(manifest,ensure_ascii=False,indent=2).encode())
    # Stage before opening destination; exclusive creation prevents overwriting.
    with tempfile.TemporaryFile() as staged:
        with zipfile.ZipFile(staged,"w",zipfile.ZIP_DEFLATED) as z:
            for p,data in entries.items():z.writestr(p,data)
        staged.seek(0)
        import shutil
        with dest.open("xb") as out:shutil.copyfileobj(staged,out)
    return manifest
