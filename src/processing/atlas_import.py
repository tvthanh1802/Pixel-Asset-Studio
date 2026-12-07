"""Import an existing grid atlas into the review/export pipeline."""
import hashlib
import re
from pathlib import Path
from src.core.registry import MAX_IMAGE, validate
from src.processing.slicer import open_source, grid_regions

def read_atlas(path):
    with Path(path).open("rb") as f:
        raw=f.read(MAX_IMAGE+1)
    return raw

def prepare(raw, sid, rows, cols, mx=0, my=0, gx=0, gy=0, mode="sprites", directions="", fps=8):
    im=open_source(raw)
    boxes=grid_regions(im,rows,cols,mx,my,gx,gy)
    w,h=boxes[0][2]-boxes[0][0],boxes[0][3]-boxes[0][1]
    if not re.fullmatch(r"[a-z0-9_-]{1,64}",sid):raise ValueError("Use a lowercase ID (a-z, 0-9, _, -)")
    if mode not in ("sprites","animation"):raise ValueError("Unknown mode")
    names=[s.strip() for s in directions.split(",")]
    if mode=="animation":
        if len(names)!=rows or len(set(names))!=rows or any(not re.fullmatch(r"[a-z0-9_-]{1,32}",n) for n in names):
            raise ValueError("Provide one unique direction/track name per row")
        if type(fps)!=int or not 1<=fps<=30:raise ValueError("FPS must be 1–30")
    cells=[]
    for i in range(rows*cols):
        y,x=divmod(i,cols)
        name=f"{sid}_{y+1:02d}_{x+1:02d}" if mode=="sprites" else f"{sid}_{names[y]}_{x:02d}"
        cell={"name":name,"path":f"assets/sprites/generated/{sid}/{name}.png"}
        if mode=="animation":cell.update(animation=names[y],frame=x)
        cells.append(cell)
    spec=validate(dict(id=sid,rows=rows,cols=cols,width=w,height=h,pack="atlas_import",category=mode,cells=cells,source_regions=boxes,**({"fps":fps} if mode=="animation" else {})))
    return spec,boxes,hashlib.sha256(raw).hexdigest()

def import_atlas(reg,raw,spec,boxes,digest):
    if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError("Source changed; preview again")
    validate(spec)
    sid=spec["id"]
    if any(r["id"].casefold()==sid.casefold() for r in reg.rows()):raise ValueError("Sheet ID already exists")
    folder=reg.root/"review"/sid
    if folder.exists() or folder.is_symlink() or folder.parent.is_symlink():raise ValueError("Existing review folder")
    # Registry validates all paths in one transaction. Exact grid regions preserve pixel dimensions.
    reg.load_plan([spec])
    reg.ingest(sid,raw,regions=boxes)
    return sid
