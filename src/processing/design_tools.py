"""Design requirements, static Godot dependency audit, and deterministic atlas packing."""
import io,json,re,zipfile,tempfile,shutil
from pathlib import Path
from collections import defaultdict
from PIL import Image
from src.factory.packs import pack_plan,library
from src.core.registry import safe_path

def design_plan(text,root):
    """Explicit Markdown rows: ASSET | pack | type | subject | style."""
    data=library(root);groups=defaultdict(list)
    for n,line in enumerate(text.splitlines(),1):
        line=line.strip().removeprefix("- ").strip()
        if not line.startswith("ASSET |"):continue
        fields=[x.strip() for x in line.split("|")]
        if len(fields)!=5:raise ValueError(f"Line {n}: expected ASSET | pack | type | subject | style")
        _,pack,kind,subject,style=fields
        if style not in data["styles"] or kind not in data["templates"]:raise ValueError(f"Line {n}: unknown type or style")
        if subject not in groups[(pack,kind,style)]:groups[(pack,kind,style)].append(subject)
    if not groups:raise ValueError("No ASSET rows found")
    result=[];ids=set();paths=set()
    for (pack,kind,style),subjects in groups.items():
        for sheet in pack_plan(pack,kind,subjects,data["styles"][style],data["templates"][kind]):
            if sheet["id"] in ids or any(c["path"] in paths for c in sheet["cells"]):raise ValueError("Conflicting design rows")
            ids.add(sheet["id"]);paths.update(c["path"] for c in sheet["cells"]);result.append(sheet)
    return result

RESOURCE=re.compile(r'res://[^"\'\s<>]+?\.(?:png|webp|jpg|jpeg|tres|tscn|svg|ogg|wav|mp3)(?=["\'\s<>)]|$)',re.I)
def dependency_report(reg,project):
    root=Path(project).resolve()
    if not (root/"project.godot").is_file():raise ValueError("Select Godot project root")
    planned={}
    for row in reg.rows():
        _,s=reg.get(row["id"])
        for c in s["cells"]:planned[c["path"]]=row["id"]
    refs=defaultdict(set);skipped=0
    import os
    for directory,dirs,files in os.walk(root,followlinks=False):
        dirs[:]=[d for d in dirs if not d.startswith(".") and d not in ("bin","obj","node_modules","addons") and not (Path(directory)/d).is_symlink()]
        for name in files:
            p=Path(directory)/name
            if p.suffix.lower() not in (".tscn",".tres",".cs",".gd",".godot") or p.is_symlink():continue
            if p.stat().st_size>4*1024*1024:skipped+=1;continue
            try:text=p.read_text(encoding="utf-8")
            except (UnicodeError,OSError):skipped+=1;continue
            for match in RESOURCE.findall(text):refs[match[6:]].add(p.relative_to(root).as_posix())
    records=[]
    for rel,users in sorted(refs.items()):
        p=(root/rel).resolve()
        if not p.is_relative_to(root):state="unsafe"
        else:state="present" if p.is_file() else "missing"
        records.append({"path":rel,"status":state,"sheet":planned.get(rel),"referenced_by":sorted(users)})
    return {"project":str(root),"references":records,"missing":sum(r["status"]=="missing" for r in records),"unplanned_missing":sum(r["status"]=="missing" and not r["sheet"] for r in records),"skipped":skipped}

def texture_atlas(reg,dest,pack=None,size=1024,padding=1,godot=False):
    """Shelf packing, paged PNGs, exact source rects, no scaling or rotation."""
    if size not in (256,512,1024,2048,4096) or not 0<=padding<=8:raise ValueError("Invalid atlas settings")
    dest=Path(dest)
    if dest.exists():raise FileExistsError(str(dest))
    entries=[];page=0;x=y=padding;row_h=0;canvas=Image.new("RGBA",(size,size))
    with tempfile.TemporaryFile() as stage:
        with zipfile.ZipFile(stage,"w",zipfile.ZIP_DEFLATED) as z:
            def flush():
                b=io.BytesIO();canvas.save(b,format="PNG");z.writestr(("assets/sprites/generated/atlases/" if godot else "")+f"atlas_{page:03d}.png",b.getvalue())
            for row in reg.rows():
                if row["status"] not in ("approved","exported"):continue
                _,spec=reg.get(row["id"])
                if pack and spec.get("pack")!=pack:continue
                reg.check(row["id"])
                for c,p in zip(spec["cells"],reg.cells(row["id"])):
                    with Image.open(p) as im:im=im.convert("RGBA")
                    w,h=im.size
                    if w+2*padding>size or h+2*padding>size:raise ValueError("Sprite too large for page")
                    if x+w+padding>size:x=padding;y+=row_h+padding;row_h=0
                    if y+h+padding>size:
                        flush();page+=1;canvas=Image.new("RGBA",(size,size));x=y=padding;row_h=0
                    canvas.paste(im,(x,y))
                    entries.append({"path":safe_path(c["path"]),"page":page,"rect":[x,y,w,h]})
                    x+=w+padding;row_h=max(row_h,h)
            if not entries:raise ValueError("No approved sprites")
            flush();manifest={"version":1,"size":size,"padding":padding,"pages":page+1,"sprites":entries}
            if godot:
                from src.processing.map_tools import atlas_texture
                for entry in entries:
                    path="assets/sprites/generated/atlases/textures/"+entry["path"].removesuffix(".png")+".tres"
                    z.writestr(path,atlas_texture(entry["page"],entry["rect"]));entry["resource"]=path
            z.writestr("atlas.json",json.dumps(manifest,ensure_ascii=False,indent=2))
        stage.seek(0)
        with dest.open("xb") as out:shutil.copyfileobj(stage,out)
    return manifest

def composite_map(tiles,layout,objects=()):
    """Preview multiple matching-size tiles and anchored overlays, no runtime game changes."""
    from src.godot.world import tile_preview
    if not tiles:raise ValueError("No tiles")
    image,_=tile_preview(tiles,layout);w,h=tiles[0].size
    for x,y,sprite in objects:
        if not 0<=x<len(layout[0]) or not 0<=y<len(layout):raise ValueError("Object outside map")
        image.alpha_composite(sprite.convert("RGBA"),(x*w+(w-sprite.width)//2,(y+1)*h-sprite.height))
    return image

def flood_fill(image,xy,color):
    """Exact RGBA fill, preserving unrelated pixels."""
    x,y=xy
    if not 0<=x<image.width or not 0<=y<image.height:return
    old=image.getpixel(xy)
    if old==color:return
    from collections import deque
    q=deque([xy]);image.putpixel(xy,color)
    while q:
        x,y=q.popleft()
        for a,b in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if 0<=a<image.width and 0<=b<image.height and image.getpixel((a,b))==old:
                image.putpixel((a,b),color);q.append((a,b))

def palette_audit(reg):
    from src.processing.image_tools import color_report,load_palette
    palette=load_palette(reg.root);report=[]
    for row in reg.rows():
        if row["status"]=="pending":continue
        total=outside=0
        try:
            for p in reg.cells(row["id"]):
                with Image.open(p) as im:r=color_report(im,palette)
                total+=r["visible"];outside+=r["outside"]
            report.append({"sheet":row["id"],"visible":total,"outside":outside,"match_percent":round(100*(total-outside)/max(1,total),2)})
        except Exception as e:report.append({"sheet":row["id"],"error":str(e)})
    return report
