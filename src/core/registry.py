"""Local asset registry, atlas extraction and non-destructive export."""
import base64
import hashlib
import io
import json
import os
import re
import sqlite3
import urllib.request
import urllib.error
from pathlib import Path
from PIL import Image
from src.processing.image_tools import quality, remove_border_background, process_cell
from src.godot.export import sprite_frames
from src.godot.world import tileset_resource

STYLE = "Original Bright Cozy fantasy, pure 2D 16-bit pixel art, warm readable palette, crisp pixel edges, no text, no logo, no shadows outside silhouette."
ROOTS = ("assets/sprites/", "assets/tilesets/")
MAX_IMAGE = 32 * 1024 * 1024

def safe_path(value):
    if not isinstance(value, str) or not re.fullmatch(r"assets/(?:sprites|tilesets)/(?:[a-z0-9_-]+/)*[a-z0-9_-]+\.png", value):
        raise ValueError("Invalid asset path: " + str(value))
    return value

def validate(spec):
    spec = dict(spec)
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", spec["id"]):
        raise ValueError("Invalid sheet ID")
    for key in ("rows", "cols", "width", "height"):
        if type(spec[key]) is not int or not 1 <= spec[key] <= (32 if key in ("rows","cols") else 512):
            raise ValueError("Invalid " + key)
    if len(spec["cells"]) != spec["rows"] * spec["cols"]:
        raise ValueError("Cell count mismatch")
    if "reference_digest" in spec and (not isinstance(spec["reference_digest"],str) or not re.fullmatch(r"[a-f0-9]{64}",spec["reference_digest"])):
        raise ValueError("Invalid reference digest")
    if "layout_digest" in spec and (not spec.get("reference_digest") or not isinstance(spec["layout_digest"],str) or not re.fullmatch(r"[a-f0-9]{64}",spec["layout_digest"])):
        raise ValueError("Invalid layout digest")
    if spec.get("reference_role") not in (None,"identity"):
        raise ValueError("Invalid reference role")
    if "repair_of" in spec:
        if (not isinstance(spec["repair_of"],str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}",spec["repair_of"])
            or spec["repair_of"]==spec["id"] or type(spec.get("repair_index")) is not int
            or not 1<=spec["repair_index"]<=1024 or not isinstance(spec.get("repair_base"),str)
            or not re.fullmatch(r"[a-f0-9]{64}",spec["repair_base"]) or spec["rows"]!=1 or spec["cols"]!=1):
            raise ValueError("Invalid repair candidate")
    paths = [safe_path(c["path"]) for c in spec["cells"]]
    if len(set(paths)) != len(paths):
        raise ValueError("Duplicate paths")
    if any(not isinstance(c["name"], str) or not c["name"].strip() for c in spec["cells"]):
        raise ValueError("Missing cell name")
    return spec

def prompt(spec):
    return ((spec.get("style") or STYLE) + f" Exact {spec['cols']} columns by {spec['rows']} rows, uniform cells, even spacing, "
            "transparent background, each object entirely inside its own cell. No grid lines. "
            + f"Target cell ratio {spec['width']}:{spec['height']}. Row-major layout: "
            + "; ".join(f"row {i//spec['cols']+1}, column {i%spec['cols']+1}: {c['name']}" for i,c in enumerate(spec["cells"])))

class Registry:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.root/"registry.sqlite")
        self.db.row_factory = sqlite3.Row
        self.db.execute("CREATE TABLE IF NOT EXISTS sheets(id TEXT PRIMARY KEY, spec TEXT NOT NULL, status TEXT NOT NULL, digest TEXT, error TEXT)")
        self.db.commit()

    def load_plan(self, specs):
        with self.db:
            for spec in specs:
                spec = validate(spec)
                old = self.db.execute("SELECT spec FROM sheets WHERE id=?", (spec["id"],)).fetchone()
                encoded = json.dumps(spec, sort_keys=True, ensure_ascii=False)
                if old and old["spec"] != encoded:
                    previous=json.loads(old["spec"])
                    if previous.get("category")=="animation":
                        previous["fps"]=spec.get("fps",8)
                        for c in previous["cells"]:c.pop("timeline_frame",None)
                    if previous.get("category")=="tileset" and "collision" not in spec:previous.pop("collision",None)
                    if previous!=spec:raise ValueError("Existing sheet ID has different specification: "+spec["id"])
                self.db.execute("INSERT OR IGNORE INTO sheets(id,spec,status) VALUES(?,?,'pending')", (spec["id"],encoded))
            paths=set(); ids=set()
            for row in self.rows():
                folded=row["id"].lower()
                if folded in ids: raise ValueError("Duplicate case-insensitive sheet ID")
                ids.add(folded)
                for cell in json.loads(row["spec"])["cells"]:
                    if cell["path"] in paths: raise ValueError("Duplicate global output path")
                    paths.add(cell["path"])

    def rows(self):
        return self.db.execute("SELECT * FROM sheets ORDER BY rowid").fetchall()

    def get(self, sheet_id):
        row = self.db.execute("SELECT * FROM sheets WHERE id=?", (sheet_id,)).fetchone()
        if row is None: raise ValueError("Unknown sheet")
        return row, json.loads(row["spec"])

    def error(self, sheet_id, message):
        with self.db:
            self.db.execute("UPDATE sheets SET error=? WHERE id=?", (str(message)[:400],sheet_id))

    def ingest(self, sheet_id, raw, regions=None):
        row, spec = self.get(sheet_id)
        if row["status"] != "pending": raise ValueError("Sheet already has a result")
        if len(raw)>MAX_IMAGE: raise ValueError("Image exceeds 32 MB")
        with Image.open(io.BytesIO(raw)) as im:
            if im.format not in ("PNG","JPEG","WEBP"): raise ValueError("Unsupported format")
            if im.width*im.height>32_000_000: raise ValueError("Image dimensions too large")
            im = im.convert("RGBA")
        cols, rows = spec["cols"], spec["rows"]
        if regions is None and (im.width % cols or im.height % rows): raise ValueError("Image does not divide evenly into grid")
        if regions is not None and (len(regions)!=len(spec["cells"]) or any(not (0<=a<c<=im.width and 0<=b<d<=im.height) for a,b,c,d in regions)):
            raise ValueError("Detected regions must match planned cells")
        layout_warnings=[]
        if spec.get("layout_digest") and regions is None:
            from src.ai.reference_studio import inspect_layout
            layout_warnings=inspect_layout(spec,im)
        w,h=im.width//cols,im.height//rows
        mismatch=w*spec["height"] != h*spec["width"]
        folder=self.root/"review"/sheet_id
        folder.mkdir(parents=True, exist_ok=True)
        import tempfile
        with tempfile.TemporaryDirectory(dir=folder) as stage:
            stage=Path(stage)
            im.save(stage/"atlas.png")
            for i,c in enumerate(spec["cells"]):
                x,y=(i%cols)*w,(i//cols)*h
                cell=im.crop(regions[i] if regions is not None else (x,y,x+w,y+h))
                cw,ch=cell.size
                if cw*spec["height"] != ch*spec["width"]:
                    scale=min(spec["width"]/cw,spec["height"]/ch)
                    cell=cell.resize((max(1,round(cw*scale)),max(1,round(ch*scale))),Image.Resampling.NEAREST)
                    padded=Image.new("RGBA",(spec["width"],spec["height"]))
                    padded.alpha_composite(cell,((padded.width-cell.width)//2,(padded.height-cell.height)//2));cell=padded
                else:cell=cell.resize((spec["width"],spec["height"]),Image.Resampling.NEAREST)
                if not cell.getchannel("A").getbbox(): raise ValueError(f"Empty cell {i+1}")
                cell.save(stage/f"{i:04d}.png")
            for p in stage.iterdir():p.replace(folder/p.name)
        with self.db:
            self.db.execute("UPDATE sheets SET status='review',digest=?,error=? WHERE id=?", (hashlib.sha256(raw).hexdigest(),"Detected regions; verify mapping manually." if regions is not None else "; ".join(layout_warnings)[:400] if layout_warnings else "Source ratio differs; cells padded. Check layout." if mismatch else None,sheet_id))

            from src.ai.recovery import clear_result
            clear_result(self,sheet_id)

    def cells(self,sheet_id):
        _,spec=self.get(sheet_id)
        folder=self.root/"review"/sheet_id
        return [folder/f"{i:04d}.png" for i in range(len(spec["cells"]))]

    def report(self,sheet_id):
        images=[]
        for p in self.cells(sheet_id):
            with Image.open(p) as im:images.append(im.convert("RGBA"))
        return quality(images)

    def edit_cell(self,sheet_id,index,box=None,remove_bg=False,colors=0,trim=False,palette=None):
        row,spec=self.get(sheet_id)
        if row["status"]!="review":raise ValueError("Only review sheets can be edited")
        paths=self.cells(sheet_id)
        if not 0<=index<len(paths):raise ValueError("Invalid cell")
        with Image.open(self.root/"review"/sheet_id/"atlas.png") as atlas:
            w,h=atlas.width//spec["cols"],atlas.height//spec["rows"]
            x,y=index%spec["cols"]*w,index//spec["cols"]*h
            box=box or (spec["source_regions"][index] if "source_regions" in spec else (x,y,x+w,y+h))
            if len(box)!=4 or not (0<=box[0]<box[2]<=atlas.width and 0<=box[1]<box[3]<=atlas.height):raise ValueError("Invalid crop")
            im=atlas.crop(box).convert("RGBA")
            if remove_bg:im=remove_border_background(im)
            im=process_cell(im,colors,trim)
            if palette:
                from src.processing.image_tools import remap_palette
                im=remap_palette(im,palette)
            scale=min(spec["width"]/im.width,spec["height"]/im.height)
            im=im.resize((max(1,round(im.width*scale)),max(1,round(im.height*scale))),Image.Resampling.NEAREST)
            canvas=Image.new("RGBA",(spec["width"],spec["height"]))
            canvas.alpha_composite(im,((canvas.width-im.width)//2,canvas.height-im.height))
            if not canvas.getchannel("A").getbbox():raise ValueError("Empty cell")
            temp=paths[index].with_suffix(".tmp")
            canvas.save(temp,format="PNG")
            backup=paths[index].with_suffix(".undo.png")
            backup.write_bytes(paths[index].read_bytes())
            temp.replace(paths[index])

    def replace_cell(self,sheet_id,index,image):
        """Replace only an explicitly reviewed cell, retaining a reversible backup."""
        row,spec=self.get(sheet_id)
        if row["status"]!="review" or type(index) is not int or not 0<=index<len(spec["cells"]):
            raise ValueError("Select a review cell")
        image=image.convert("RGBA")
        if image.size!=(spec["width"],spec["height"]) or not image.getchannel("A").getbbox():
            raise ValueError("Invalid replacement dimensions or empty image")
        path=self.cells(sheet_id)[index]
        import tempfile
        with tempfile.TemporaryDirectory(dir=path.parent) as stage:
            stage=Path(stage)
            replacement=stage/"replacement.png";image.save(replacement)
            undo=stage/"undo.png";undo.write_bytes(path.read_bytes())
            undo.replace(path.with_suffix(".undo.png"))
            replacement.replace(path)

    def undo_cell(self,sheet_id,index):
        row,_=self.get(sheet_id)
        if row["status"]!="review":raise ValueError("Only review sheets can be edited")
        paths=self.cells(sheet_id)
        if not 0<=index<len(paths):raise ValueError("Invalid cell")
        p=paths[index];backup=p.with_suffix(".undo.png")
        if not backup.exists():raise ValueError("No previous edit")
        previous=p.read_bytes();temp=p.with_suffix(".tmp")
        temp.write_bytes(backup.read_bytes());temp.replace(p);backup.write_bytes(previous)

    def manifest(self,sheet_id):
        _,spec=self.get(sheet_id)
        return {"sheet_id":sheet_id,"cell_size":[spec["width"],spec["height"]],"fps":spec.get("fps",8),**({"collision":spec["collision"]} if "collision" in spec else {}),"cells":[{**c,"resource":"res://"+c["path"],"row":i//spec["cols"],"column":i%spec["cols"]} for i,c in enumerate(spec["cells"])]}

    def animation_settings(self,sheet_id,fps,order):
        row,spec=self.get(sheet_id)
        if row["status"]!="review" or spec.get("category")!="animation":raise ValueError("Animation must be in review")
        if type(fps) is not int or not 1<=fps<=30:raise ValueError("FPS must be 1–30")
        n=spec["cols"]
        if sorted(order)!=list(range(n)):raise ValueError("Order must be a permutation")
        spec["fps"]=fps
        for c in spec["cells"]:
            c["timeline_frame"]=order.index(c["frame"])
        with self.db:self.db.execute("UPDATE sheets SET spec=? WHERE id=?",(json.dumps(spec,sort_keys=True,ensure_ascii=False),sheet_id))

    def collision_settings(self,sheet_id,indices):
        row,spec=self.get(sheet_id)
        if row["status"]!="review" or spec.get("category")!="tileset":raise ValueError("Tileset must be in review")
        if any(type(i) is not int or not 0<=i<len(spec["cells"]) for i in indices):raise ValueError("Invalid tile index")
        spec["collision"]=sorted(set(indices))
        with self.db:self.db.execute("UPDATE sheets SET spec=? WHERE id=?",(json.dumps(spec,sort_keys=True,ensure_ascii=False),sheet_id))

    def revision(self,sheet_id):
        _,spec=self.get(sheet_id)
        n=2
        while self.db.execute("SELECT 1 FROM sheets WHERE id=?",(f"{sheet_id}_v{n}",)).fetchone():n+=1
        spec["id"]=f"{sheet_id}_v{n}"
        for c in spec["cells"]:
            c["path"]=c["path"][:-4]+f"_v{n}.png"
        spec["revision_of"]=sheet_id
        self.load_plan([spec])
        return spec["id"]

    def stats(self):
        counts={}
        for row in self.rows():
            state=row["status"];count=len(json.loads(row["spec"])["cells"])
            n,m=counts.get(state,(0,0));counts[state]=(n+1,m+count)
        return counts

    def check(self,sheet_id):
        _,spec=self.get(sheet_id)
        warnings=[]
        for i,p in enumerate(self.cells(sheet_id)):
            if not p.is_file():raise ValueError(f"Missing cell {i+1}")
            with Image.open(p) as im:
                if im.size!=(spec["width"],spec["height"]):raise ValueError(f"Wrong size cell {i+1}")
                if not im.convert("RGBA").getchannel("A").getbbox():raise ValueError(f"Empty cell {i+1}")
        return self.report(sheet_id)

    def approve(self, sheet_id):
        row,spec=self.get(sheet_id)
        if spec.get("repair_of"):raise ValueError("Apply the repair candidate to the original sheet instead")
        if row["status"]!="review": raise ValueError("Only review sheets can be approved")
        self.check(sheet_id)
        with self.db: self.db.execute("UPDATE sheets SET status='approved' WHERE id=?", (sheet_id,))

    def export_preflight(self, sheet_id, project):
        row,spec=self.get(sheet_id)
        if row["status"] not in ("approved","exported"): raise ValueError("Approve first")
        project=Path(project).resolve()
        if not (project/"project.godot").is_file(): raise ValueError("Select Godot project root")
        self.check(sheet_id)
        outputs=[]
        for i,c in enumerate(spec["cells"]):
            dst=(project/safe_path(c["path"])).resolve()
            if not dst.is_relative_to(project): raise ValueError("Unsafe destination")
            src=self.root/"review"/sheet_id/f"{i:04d}.png"
            if not src.is_file(): raise ValueError("Missing review file")
            if dst.exists() and dst.read_bytes()!=src.read_bytes(): raise FileExistsError(str(dst))
            outputs.append((src,dst))
        extra={"assets/sprites/generated/metadata/"+sheet_id.lower()+".json":json.dumps(self.manifest(sheet_id),ensure_ascii=False,indent=2).encode()}
        if spec.get("category")=="animation":
            extra["assets/sprites/generated/metadata/"+sheet_id.lower()+".tres"]=sprite_frames(spec).encode()
        if spec.get("category")=="tileset":
            extra["assets/sprites/generated/metadata/"+sheet_id.lower()+".tres"]=tileset_resource(spec).encode()
        extras=[]
        for rel,data in extra.items():
            dst=(project/rel).resolve()
            if not dst.is_relative_to(project):raise ValueError("Unsafe metadata destination")
            if dst.exists() and dst.read_bytes()!=data:raise FileExistsError(str(dst))
            extras.append((dst,data))
        return outputs,extras

    def export(self, sheet_id, project):
        outputs,extras=self.export_preflight(sheet_id,project)
        for src,dst in outputs:
            dst.parent.mkdir(parents=True,exist_ok=True)
            if not dst.exists():
                with dst.open("xb") as f: f.write(src.read_bytes())
        for dst,data in extras:
            dst.parent.mkdir(parents=True,exist_ok=True)
            if not dst.exists():
                with dst.open("xb") as f:f.write(data)
        with self.db: self.db.execute("UPDATE sheets SET status='exported' WHERE id=?", (sheet_id,))
        return [str(dst) for _,dst in outputs]

def generate(spec, key, base="http://127.0.0.1:1413/v1",root=None):
    """Use documented Gateway API only; one request, no retry or account routing."""
    if base.rstrip("/") != "http://127.0.0.1:1413/v1": raise ValueError("Expected local Gateway")
    ratio=spec["cols"]*spec["width"]/(spec["rows"]*spec["height"])
    size=min(((1024,1024),(1536,1024),(1024,1536),(1536,864),(864,1536)),key=lambda wh:abs(wh[0]/wh[1]-ratio))
    from src.ai.provider_assets import provider_prompt
    payload={"model":"muse-image","prompt":provider_prompt(spec,"Muse"),"n":1,"size":f"{size[0]}x{size[1]}"}
    if spec.get("reference_digest"):
        if root is None:raise ValueError("Missing reference workspace")
        from src.ai.references import reference_data
        ref=reference_data(root,spec["reference_digest"])
        role=("Preserve the character identity from the attached image, adapt pose and expression to the requested cell." if spec.get("reference_role")=="identity" else "Use the attached image only as an art-style reference, not as a subject to copy.")
        prompt_text=payload["prompt"]+f"\n{role} Output aspect ratio {size[0]}:{size[1]}."
        parts=[{"type":"text","text":prompt_text},{"type":"image_url","image_url":{"url":ref}}]
        if spec.get("layout_digest"):
            parts.append({"type":"image_url","image_url":{"url":reference_data(root,spec["layout_digest"])}})
        chat_payload={"model":"muse-image","messages":[{"role":"user","content":parts}],"stream":False,"new_chat":True}
        req=urllib.request.Request(base+"/chat/completions",data=json.dumps(chat_payload).encode(),headers={"Content-Type":"application/json","Authorization":"Bearer "+key})
        with urllib.request.urlopen(req,timeout=600) as response:
            raw=response.read(2_000_001)
        if len(raw)>2_000_000:raise ValueError("Response too large")
        meta=json.loads(raw).get("muse",{})
        if meta.get("partial"):raise ValueError("Partial Muse result")
        images=[r["url"] for r in meta.get("media",[]) if r.get("kind")=="image"]
        if len(images)!=1:raise ValueError("Expected exactly one reference-guided image")
        url=images[0]
        if not url.startswith("http://127.0.0.1:1413/api/media/"):raise ValueError("Expected local Gateway media URL")
        with urllib.request.urlopen(url,timeout=60) as response:return response.read(MAX_IMAGE+1)
    req=urllib.request.Request(base+"/images/generations",data=json.dumps(payload).encode(),headers={"Content-Type":"application/json","Authorization":"Bearer "+key})
    with urllib.request.urlopen(req,timeout=600) as response:
        result=json.load(response)
    if len(result["data"])!=1: raise ValueError("Expected exactly one image")
    item=result["data"][0]
    if item.get("b64_json"):
        encoded=item["b64_json"]
        if len(encoded)>4*((MAX_IMAGE+2)//3):raise ValueError("Image exceeds 32 MB")
        raw=base64.b64decode(encoded,validate=True)
        if len(raw)>MAX_IMAGE:raise ValueError("Image exceeds 32 MB")
        return raw
    url=item["url"]
    if not url.startswith(("https://","http://127.0.0.1:1413/")): raise ValueError("Unsupported image URL")
    with urllib.request.urlopen(url,timeout=60) as response:
        return response.read(MAX_IMAGE+1)
