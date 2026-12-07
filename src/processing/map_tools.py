"""Portable map documents, Godot atlas resources and production reports."""
import json,re
from pathlib import Path
from PIL import Image
from src.core.registry import safe_path
from src.processing.design_tools import composite_map,palette_audit
from src.processing.downloads import qc_project
from src.core.operations import Queue

def atlas_texture(page,rect,root="assets/sprites/generated/atlases"):
    if not re.fullmatch(r"assets/sprites/generated/atlases(?:/[a-z0-9_-]+)*",root):raise ValueError("Invalid atlas root")
    if type(page) is not int or page<0 or len(rect)!=4 or any(type(v) is not int for v in rect) or min(rect[:2])<0 or min(rect[2:])<=0:raise ValueError("Invalid rectangle")
    return ('[gd_resource type="AtlasTexture" load_steps=2 format=3]\n\n'
        f'[ext_resource type="Texture2D" path="res://{root}/atlas_{page:03d}.png" id="1"]\n\n'
        '[resource]\natlas = ExtResource("1")\n'
        f'region = Rect2({rect[0]}, {rect[1]}, {rect[2]}, {rect[3]})\nfilter_clip = true\n')

def map_document(tiles,layout,objects,placed):
    data={"version":1,"tiles":[safe_path(x[0]) for x in tiles],"layout":layout,"objects":[safe_path(x[0]) for x in objects],"placed":[[x,y,i] for (x,y),i in sorted(placed.items())]}
    validate_map(data);return data

def validate_map(data):
    if data.get("version")!=1:raise ValueError("Unsupported map version")
    tiles,objects,layout,placed=(data[k] for k in ("tiles","objects","layout","placed"))
    if not 1<=len(tiles)<=256 or len(objects)>256 or not 1<=len(layout)<=32 or not 1<=len(layout[0])<=32:raise ValueError("Invalid map dimensions")
    for x in tiles+objects:safe_path(x)
    w,h=len(layout[0]),len(layout)
    if any(len(row)!=w or any(type(i) is not int or not 0<=i<len(tiles) for i in row) for row in layout):raise ValueError("Invalid tiles")
    seen=set()
    for x,y,i in placed:
        if any(type(v) is not int for v in (x,y,i)) or not 0<=x<w or not 0<=y<h or not 0<=i<len(objects) or (x,y) in seen:raise ValueError("Invalid object")
        seen.add((x,y))
    return data

def load_map_assets(reg,data):
    validate_map(data);lookup={}
    for row in reg.rows():
        if row["status"]=="pending":continue
        _,s=reg.get(row["id"])
        for c,p in zip(s["cells"],reg.cells(row["id"])):lookup[c["path"]]=p
    def get(paths):
        result=[]
        for path in paths:
            if path not in lookup:raise ValueError("Missing workspace sprite: "+path)
            with Image.open(lookup[path]) as im:result.append((path,im.convert("RGBA")))
        return result
    tiles=get(data["tiles"]);objects=get(data["objects"])
    if any(i.size!=tiles[0][1].size for _,i in tiles):raise ValueError("Tile sizes differ")
    placed={(x,y):i for x,y,i in data["placed"]}
    return tiles,objects,data["layout"],placed

def production_report(reg):
    q=Queue(reg);stats=reg.stats();quality=qc_project(reg);palette=palette_audit(reg)
    jobs={r[0]:r[1] for r in q.db.execute("SELECT state,count(*) FROM jobs GROUP BY state")}
    return {"version":1,"sheet_and_cell_counts":stats,"job_counts":jobs,"quality":quality,"palette":palette}
