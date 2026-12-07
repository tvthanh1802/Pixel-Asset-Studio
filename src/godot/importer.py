"""Import existing standalone PNG assets into review without editing the game."""
import os,hashlib,io,tempfile
from pathlib import Path
from PIL import Image
from src.core.registry import safe_path,MAX_IMAGE
from src.quality.acceptance import checked_path

def inspect_png(root,rel):
    safe_path(rel)
    p=checked_path(root,rel)
    if not p.is_file():raise ValueError("Not a regular PNG file")
    with p.open("rb") as f:raw=f.read(MAX_IMAGE+1)
    if len(raw)>MAX_IMAGE:raise ValueError("File exceeds 32 MB")
    with Image.open(io.BytesIO(raw)) as im:
        if im.format!="PNG" or not 1<=im.width<=512 or not 1<=im.height<=512:raise ValueError("Expected PNG, dimensions 1–512")
        if not im.convert("RGBA").getchannel("A").getbbox():raise ValueError("Empty image")
        return raw,im.size

def scan(reg,project):
    root=Path(project).resolve()
    if not (root/"project.godot").is_file():raise ValueError("Select Godot project root")
    known={c["path"] for row in reg.rows() for c in reg.get(row["id"])[1]["cells"]}
    results=[]
    for base in ("assets/sprites","assets/tilesets"):
        try:folder=checked_path(root,base)
        except ValueError:continue
        for directory,dirs,files in os.walk(folder,followlinks=False):
            dirs[:]=sorted(d for d in dirs if not (Path(directory)/d).is_symlink() and d!="metadata" and not d.startswith("."))
            for name in sorted(files):
                if not name.lower().endswith(".png"):continue
                rel=(Path(directory)/name).relative_to(root).as_posix()
                item={"path":rel,"state":"registered" if rel in known else "ready","detail":""}
                if rel not in known:
                    try:
                        raw,size=inspect_png(root,rel)
                        item.update(width=size[0],height=size[1],sha256=hashlib.sha256(raw).hexdigest())
                    except Exception as e:item.update(state="skipped",detail=str(e))
                results.append(item)
    return results

def import_selected(reg,project,items):
    root=Path(project).resolve()
    if not (root/"project.godot").is_file():raise ValueError("Select Godot project root")
    if not 1<=len(items)<=100:raise ValueError("Select 1–100 PNG files")
    known={c["path"] for row in reg.rows() for c in reg.get(row["id"])[1]["cells"]}
    ids={r["id"] for r in reg.rows()}
    staged=[]
    for item in items:
        rel=item["path"]
        if rel in known or item["state"]!="ready":raise ValueError("Already registered or not eligible: "+rel)
        raw,(w,h)=inspect_png(root,rel)
        if hashlib.sha256(raw).hexdigest()!=item["sha256"]:raise ValueError("File changed; scan again: "+rel)
        sid="import_"+hashlib.sha256(rel.encode()).hexdigest()[:24]
        if sid in ids or (reg.root/"review"/sid).exists() or (reg.root/"review"/sid).is_symlink() or (reg.root/"review").is_symlink():
            raise ValueError("Existing review or ID: "+sid)
        spec={"id":sid,"rows":1,"cols":1,"width":w,"height":h,"pack":"imported","cells":[{"name":Path(rel).stem,"path":rel}]}
        staged.append((spec,item["sha256"]));known.add(rel);ids.add(sid)
    # Register in one transaction; ingest sequentially, preserving completed entries if interrupted.
    reg.load_plan([s for s,_ in staged])
    done=[]
    for spec,expected in staged:
        raw,_=inspect_png(root,spec["cells"][0]["path"])
        if hashlib.sha256(raw).hexdigest()!=expected:raise ValueError("File changed during import; inspect pending sheets")
        reg.ingest(spec["id"],raw)
        # Preserve exact original PNG bytes; avoids false conflict on existing game output.
        dst=reg.cells(spec["id"])[0]
        with tempfile.TemporaryDirectory(dir=dst.parent) as stage:
            p=Path(stage)/"original.png";p.write_bytes(raw);p.replace(dst)
        done.append(spec["id"])
    return done
