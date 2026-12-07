"""Read-only installed asset acceptance; not a runtime certification."""
import hashlib
import json
from collections import Counter
from pathlib import Path
from PIL import Image
from studio import validate, safe_path
from integration_v2000 import audit
from godot_export import sprite_frames
from world import tileset_resource

def checked_path(root, relative):
    p=root
    for part in Path(relative).parts:
        if part in ("..",".") or Path(part).is_absolute():
            raise ValueError("Unsafe path")
        p=p/part
        if p.is_symlink():
            raise ValueError("Symbolic link")
    if not p.resolve().is_relative_to(root):
        raise ValueError("Outside project")
    return p

def digest(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()

def acceptance_report(reg,project):
    refs=audit(reg,project)
    root=Path(refs["project"]); results=[]; known_paths=set(); known_ids=set()
    def record(sheet,path,state,detail="",expected=None,actual=None):
        results.append(dict(sheet=sheet,path=path,state=state,detail=detail,expected=expected,actual=actual))
    def compare(sheet,rel,expected):
        try:
            p=checked_path(root,rel)
            if not p.exists():record(sheet,rel,"missing",expected=expected);return
            if not p.is_file():raise ValueError("Not a regular file")
            actual=digest(p)
            record(sheet,rel,"match" if actual==expected else "conflict",expected=expected,actual=actual)
        except (ValueError,OSError) as e:record(sheet,rel,"unsafe",str(e),expected=expected)
    for row in reg.rows():
        sid=row["id"]
        try:
            spec=validate(json.loads(row["spec"]))
            if spec["id"]!=sid:raise ValueError("Registry ID mismatch")
            if sid.casefold() in known_ids:raise ValueError("Duplicate sheet ID")
            known_ids.add(sid.casefold())
            for cell in spec["cells"]:
                if cell["path"] in known_paths:raise ValueError("Duplicate output path: "+cell["path"])
                known_paths.add(cell["path"])
            if row["status"] not in ("approved","exported"):
                record(sid,"","unfinished",row["status"]);continue
            for i,cell in enumerate(spec["cells"]):
                rel=safe_path(cell["path"])
                try:
                    src=checked_path(reg.root,f"review/{sid}/{i:04d}.png")
                    if not src.is_file():raise ValueError("Missing approved source")
                    with Image.open(src) as im:
                        if im.format!="PNG" or im.size!=(spec["width"],spec["height"]):raise ValueError("Invalid approved PNG format or dimensions")
                        if not im.convert("RGBA").getchannel("A").getbbox():raise ValueError("Empty approved sprite")
                    expected=digest(src)
                except (ValueError,OSError) as e:record(sid,rel,"source_error",str(e));continue
                compare(sid,rel,expected)
            base="assets/sprites/generated/metadata/"+sid.lower()
            metadata=json.dumps(reg.manifest(sid),ensure_ascii=False,indent=2).encode()
            compare(sid,base+".json",hashlib.sha256(metadata).hexdigest())
            if spec.get("category") in ("animation","tileset"):
                resource=(sprite_frames(spec) if spec["category"]=="animation" else tileset_resource(spec)).encode()
                compare(sid,base+".tres",hashlib.sha256(resource).hexdigest())
        except Exception as e:record(sid,"","source_error",str(e))
    for ref in refs["references"]:
        if ref["status"]!="present":
            record(ref["sheet"],ref["path"],"reference_"+ref["status"],", ".join(ref["referenced_by"]))
    counts=dict(Counter(r["state"] for r in results))
    return dict(version=10000,project=str(root),counts=counts,records=results,skipped=refs["skipped"],
                static_pass=bool(counts.get("match")) and all(r["state"]=="match" for r in results) and refs["skipped"]==0,
                runtime_verified=False)
