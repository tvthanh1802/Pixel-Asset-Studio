"""Isolated cell regeneration and explicit non-destructive application."""
import copy
import hashlib
import json
from PIL import Image
from src.core.registry import validate
from src.ai.reference_studio import layout_digest


def repair_plan(reg,sid,index,guidance):
    row,s=reg.get(sid)
    if row["status"]!="review" or s.get("repair_of"):
        raise ValueError("Select an original review sheet")
    if type(index) is not int or not 1<=index<=len(s["cells"]):
        raise ValueError("Select a valid cell")
    guidance=guidance.strip()
    if not 1<=len(guidance)<=1000:
        raise ValueError("Correction 1–1000 characters")
    attempts=sum(1 for r in reg.rows() for x in [json.loads(r["spec"])] if x.get("repair_of")==sid and x.get("repair_index")==index)
    if attempts>=2:
        raise ValueError("Maximum two repair candidates per cell")
    original=reg.cells(sid)[index-1]
    digest=hashlib.sha256(original.read_bytes()).hexdigest()
    new_id="repair_"+hashlib.sha256(f"{sid}:{index}:{attempts}".encode()).hexdigest()[:24]
    spec=copy.deepcopy(s)
    for k in ("revision_of","source_regions","collision","layout_digest"):
        spec.pop(k,None)
    # Preserve semantic category and style but isolate metadata from animation export.
    cell=copy.deepcopy(s["cells"][index-1])
    cell["path"]=f"assets/sprites/generated/repair_candidates/{new_id}.png"
    spec.update(id=new_id,rows=1,cols=1,cells=[cell],repair_of=sid,repair_index=index,repair_base=digest,
                style=(s.get("style") or "")+"\nRepair this one cell only; preserve original identity and scale. "+guidance)
    if len(spec["style"])>4000:raise ValueError("Correction makes style too long")
    if spec.get("reference_digest"):spec["layout_digest"]=layout_digest(reg.root,spec)
    reg.load_plan([validate(spec)])
    return new_id


def apply_repair(reg,candidate):
    row,s=reg.get(candidate)
    s=validate(s)
    if row["status"]!="review" or not s.get("repair_of"):
        raise ValueError("Candidate needs a generated review image")
    target=s["repair_of"]
    parent,original=reg.get(target)
    if parent["status"]!="review":raise ValueError("Original must still be in review")
    index=s["repair_index"]-1
    if not 0<=index<len(original["cells"]):raise ValueError("Invalid original cell")
    path=reg.cells(target)[index]
    before=path.read_bytes()
    if hashlib.sha256(before).hexdigest()!=s["repair_base"]:
        raise ValueError("Original cell changed; candidate is stale")
    with Image.open(reg.cells(candidate)[0]) as im:
        if im.format!="PNG" or im.size!=(original["width"],original["height"]) or not im.convert("RGBA").getchannel("A").getbbox():
            raise ValueError("Invalid repair candidate")
        replacement=im.convert("RGBA")
    reg.replace_cell(target,index,replacement)
    return target
