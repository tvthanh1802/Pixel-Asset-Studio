"""Explicit download mapping, pixel editing and project QC."""
import hashlib,json,re
from pathlib import Path
from collections import defaultdict
from PIL import Image
from src.core.registry import MAX_IMAGE

def match_downloads(reg,folder):
    """Only exact IDs or ID-prefixed filenames; ambiguous names require manual mapping."""
    pending={r["id"]:r["id"].lower() for r in reg.rows() if r["status"]=="pending"}
    by_name=defaultdict(list)
    for i,name in pending.items():by_name[name].append(i)
    files=[]
    for p in sorted(Path(folder).iterdir(),key=lambda p:p.name.lower()):
        if not p.is_file() or p.is_symlink() or p.suffix.lower() not in (".png",".jpg",".jpeg",".webp"):continue
        stem=p.stem.lower()
        matches=by_name.get(stem,[])
        if not matches:matches=[i for i,name in pending.items() if stem.startswith(name+"__")]
        files.append({"path":p,"suggestion":matches[0] if len(matches)==1 else None})
    counts=defaultdict(int)
    for f in files:
        if f["suggestion"]:counts[f["suggestion"]]+=1
    for f in files:
        if counts[f["suggestion"]]>1:f["suggestion"]=None
    return files

def import_mapped(reg,mapping):
    """Validate one-to-one mapping before import; report failures separately."""
    pairs=list(mapping)
    if len({i for i,p in pairs})!=len(pairs) or len({Path(p).resolve() for i,p in pairs})!=len(pairs):raise ValueError("Duplicate sheet or file")
    for i,p in pairs:
        if reg.get(i)[0]["status"]!="pending":raise ValueError("Only pending sheets")
    results=[]
    for i,p in pairs:
        try:
            p=Path(p)
            if p.stat().st_size>MAX_IMAGE:raise ValueError("Image exceeds size limit")
            reg.ingest(i,p.read_bytes());results.append((i,None))
        except Exception as e:results.append((i,str(e)))
    return results

def save_pixels(reg,sheet,index,image):
    row,spec=reg.get(sheet)
    if row["status"]!="review":raise ValueError("Only review sheets")
    paths=reg.cells(sheet)
    if not 0<=index<len(paths):raise ValueError("Invalid cell")
    im=image.convert("RGBA")
    if im.size!=(spec["width"],spec["height"]) or not im.getchannel("A").getbbox():raise ValueError("Wrong size or empty sprite")
    path=paths[index];tmp=path.with_suffix(".tmp")
    im.save(tmp,format="PNG");path.with_suffix(".undo.png").write_bytes(path.read_bytes());tmp.replace(path)

def qc_project(reg):
    """Exact decoded-pixel duplicates across sheets; structural failures."""
    seen={};warnings=[];errors=[];checked=0
    for row in reg.rows():
        if row["status"]=="pending":continue
        sid=row["id"]
        try:
            for warning in reg.check(sid):warnings.append({"sheet":sid,"message":warning})
            for i,p in enumerate(reg.cells(sid)):
                with Image.open(p) as im:
                    im=im.convert("RGBA");digest=hashlib.sha256(str(im.size).encode()+im.tobytes()).hexdigest()
                if digest in seen and seen[digest][0]!=sid:warnings.append({"sheet":sid,"message":f"Cell {i+1} identical to {seen[digest][0]}/{seen[digest][1]+1}"})
                seen.setdefault(digest,(sid,i));checked+=1
        except Exception as e:errors.append({"sheet":sid,"message":str(e)})
    return {"checked":checked,"errors":errors,"warnings":warnings}
