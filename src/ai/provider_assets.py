"""Deterministic prompt guidance and opt-in sprite normalizing/analysis."""
import json,hashlib
from collections import defaultdict
from PIL import Image
from src.core.registry import prompt
from src.processing.image_tools import remove_border_background
from src.processing.image_tools import remap_palette

GUIDANCE={
"animation":"All frames depict the same identity, proportions, outfit and pixel scale. Use consistent baseline and no camera rotation between frames except the requested facing.",
"portrait":"Preserve face shape, hair, eye color and clothing in each expression; vary only facial expression.",
"tileset":"Use matching edge transitions and identical tile scale; no perspective distortion.",
"building":"Preserve footprint, roof silhouette and doorway position across variants.",
"seasonal":"Preserve silhouette and anchor across seasons; change seasonal details only.",
"ui":"Keep icon size and silhouette consistent across states.",
"vfx":"Keep effect center fixed and preserve transparent margin."
}
def provider_prompt(spec,provider="Muse"):
    if provider not in ("Muse","ComfyUI"):raise ValueError("Unknown provider")
    if spec.get("prompt_version")==4000:
        from src.ai.prompts import premium_prompt
        return premium_prompt(spec,provider) + reference_guidance(spec,provider)
    base=prompt(spec);extra=GUIDANCE.get(spec.get("category"),"Consistent pixel scale, silhouette and palette across cells.")
    format_hint="Return one atlas image only, without labels or captions." if provider=="Muse" else ("Single portrait atlas, clean illustration, no labels, no grid lines." if spec.get("category")=="portrait" else "Single sprite atlas, hard pixel edges, no labels, no grid lines.")
    from src.ai.prompts import art_guidance
    return f"{base}\n{extra}\n{art_guidance(spec)}\n{format_hint}" + reference_guidance(spec,provider)

def reference_guidance(spec,provider):
    if provider == "Muse" and spec.get("layout_digest"):
        return (("\nImage 1 defines the character identity; preserve face, hair, clothes and palette. " if spec.get("reference_role")=="identity" else "\nImage 1 is style only. ") + "Image 2 is a technical layout guide only: follow its exact cell positions and proportions, "
                "not the sample numbers, lines or background. Never draw the guide itself. "
                "Use only the named subjects in row-major order.")
    return ""

def normalize(im,size,remove=False,tolerance=12,alpha_threshold=0,trim=False,palette=None):
    if not 0<=tolerance<=80 or not 0<=alpha_threshold<=254:raise ValueError("Invalid normalization threshold")
    im=im.convert("RGBA")
    if remove:im=remove_border_background(im,tolerance)
    if alpha_threshold:
        im.putalpha(im.getchannel("A").point(lambda a:0 if a<=alpha_threshold else a))
    if trim:
        bounds=im.getchannel("A").getbbox()
        if not bounds:raise ValueError("Empty sprite")
        im=im.crop(bounds)
    if not im.getchannel("A").getbbox():raise ValueError("Empty sprite")
    if palette:im=remap_palette(im,palette)
    # Scale only if necessary; avoid stretching small sprites.
    scale=min(1,size[0]/im.width,size[1]/im.height)
    if scale<1:im=im.resize((max(1,round(im.width*scale)),max(1,round(im.height*scale))),Image.Resampling.NEAREST)
    out=Image.new("RGBA",size);out.paste(im,((size[0]-im.width)//2,size[1]-im.height));return out

def visual_hash(im):
    # Composite on neutral background, retain silhouette; 64-bit luminance dHash.
    im=im.convert("RGBA");bg=Image.new("RGBA",im.size,(128,128,128,255));bg.alpha_composite(im)
    tiny=bg.convert("L").resize((9,8),Image.Resampling.LANCZOS)
    bits=0
    for y in range(8):
        for x in range(8):bits=(bits<<1)|(tiny.getpixel((x,y))>tiny.getpixel((x+1,y)))
    return bits

def near_duplicates(reg,max_distance=4,limit=500):
    if not 0<=max_distance<=7:raise ValueError("Distance 0–7")
    buckets=defaultdict(list);results=[];checked=0
    for row in reg.rows():
        if row["status"]=="pending":continue
        for i,p in enumerate(reg.cells(row["id"])):
            if not p.is_file():continue
            try:
                with Image.open(p) as im:h=visual_hash(im);size=im.size
            except OSError:continue
            candidates={}
            for band in range(8):
                for sid,j,old in buckets[(size,band,(h>>(band*8))&255)]:
                    candidates[(sid,j)]=old
            for (sid,j),old in candidates.items():
                if sid==row["id"]:continue
                distance=(h^old).bit_count()
                if distance<=max_distance:
                    results.append({"sheet":row["id"],"cell":i,"other_sheet":sid,"other_cell":j,"distance":distance})
                    if len(results)>=limit:return {"checked":checked+1,"matches":results,"truncated":True}
            for band in range(8):buckets[(size,band,(h>>(band*8))&255)].append((row["id"],i,h))
            checked+=1
    return {"checked":checked,"matches":results,"truncated":False}

def revision_family(reg,sheet):
    _,spec=reg.get(sheet)
    root=spec.get("revision_of",sheet)
    visited=set()
    while True:
        if root in visited:raise ValueError("Cyclic revision chain")
        visited.add(root)
        _,s=reg.get(root)
        if not s.get("revision_of"):break
        root=s["revision_of"]
    result=[]
    for row in reg.rows():
        s=json.loads(row["spec"]);parent=s.get("revision_of");seen=set()
        while parent and parent!=root and parent not in seen:
            seen.add(parent)
            try:_,p=reg.get(parent)
            except ValueError:break
            parent=p.get("revision_of")
        if row["id"]==root or parent==root:result.append(dict(id=row["id"],status=row["status"]))
    return result

def readiness(reg,project=None):
    out=[]
    for row in reg.rows():
        sid=row["id"];state=row["status"];reason=[]
        if state not in ("approved","exported"):reason.append("Not approved")
        else:
            try:
                if project:reg.export_preflight(sid,project)
                else:reg.check(sid)
            except Exception as e:reason.append(str(e))
        out.append({"sheet":sid,"status":state,"ready":not reason,"reasons":reason})
    return {"ready":sum(x["ready"] for x in out),"total":len(out),"destination_checked":bool(project),"sheets":out}
