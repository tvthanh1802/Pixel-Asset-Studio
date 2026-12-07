"""Stable, namespaced production plans and editable style presets."""
import json,re
from src.factory.planner import slug
from src.core.game_data import atomic_json

PRESETS={
"bright_cozy":"Original Bright Cozy 16-bit pixel art, warm greens, earth tones, golden light, crisp readable silhouettes, orthographic top-down three-quarter view.",
"mistwood":"Original magical woodland pixel art, muted teal foliage, violet shadows, luminous accents, crisp readable silhouettes, top-down three-quarter view.",
"ancient_mine":"Original fantasy mine pixel art, warm stone, copper and blue crystal accents, crisp readable silhouettes, top-down three-quarter view.",
"greenhaven":"Original Bright Cozy village pixel art, warm ochre roofs, moss greens, sunlight, consistent top-down three-quarter view.",
"meadow":"Original sunny fantasy farmland pixel art, fresh greens, flowers, warm soil, clear silhouettes, top-down three-quarter view.",
"aether_ruins":"Original ancient magical ruin pixel art, weathered sandstone, teal runes and violet accents, consistent top-down three-quarter view.",
}
TEMPLATES={
"seasonal":"Keep identical silhouette, anchor, scale and perspective across seasons. Only change seasonal foliage and surface details.",
"building":"Original fantasy architecture, consistent top-down three-quarter view, readable doorway, coherent roof and footprint.",
"interior":"Original fantasy interior props, consistent top-down three-quarter view, isolated objects, clear silhouettes.",
"creature":"Original creature with consistent body proportions, four directional rows, four successive looping walk frames in each row, anchored feet.",
"vfx":"Original magic effect, four successive frames from anticipation through peak to fade, fixed center, transparent background.",
"ui":"Original game interface icon, consistent silhouette and dimensions across interaction states, no text.",
}
SEASONS=("spring","summer","autumn","winter")
BUILDINGS=("cottage","forge","inn","library","mill","greenhouse","workshop","shrine")
INTERIORS=("bed","table","chair","bookshelf","counter","stove","chest","lamp")
def key(value):
    if not re.fullmatch(r"[a-z0-9_-]{1,32}",value):raise ValueError("ID: 1–32 lowercase ASCII letters, digits, _ or -")
    return value

def library(root):
    p=root/"prompt_library.json"
    data=json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"styles":{},"templates":{}}
    return {"styles":{**PRESETS,**data["styles"]},"templates":{**TEMPLATES,**data["templates"]}}

def save_entry(root,group,name,text):
    if group not in ("styles","templates"):raise ValueError("Invalid group")
    key(name)
    if not 1<=len(text.strip())<=4000:raise ValueError("Description must have 1–4000 characters")
    data=library(root);data[group][name]=text.strip();atomic_json(root/"prompt_library.json",data)

def pack_plan(pack,kind,subjects,style,template):
    from src.core.registry import validate
    key(pack)
    if len(pack)>28:raise ValueError("Pack ID maximum 28 characters")
    sizes={"seasonal":(32,32),"building":(64,64),"interior":(32,32),"creature":(32,32),"vfx":(64,64),"ui":(32,32)}
    if kind not in sizes:raise ValueError("Unknown pack type")
    if not subjects or len(subjects)>100:raise ValueError("Choose 1–100 subjects")
    if not style.strip() or not template.strip():raise ValueError("Choose style and template")
    w,h=sizes[kind];result=[];seen=set()
    for subject in subjects:
        name=slug(subject)
        if not name or len(name)>32 or name in seen:raise ValueError("Subject IDs must be distinct ASCII slugs up to 32 characters")
        seen.add(name)
        variants=SEASONS if kind in ("seasonal","building") else ("oak","walnut","painted","enchanted")
        if kind=="creature":
            cells=[dict(name=f"{subject}, {d}, walk frame {f+1}",path=f"assets/sprites/generated/packs/{pack}/{kind}/{name}_{d}_{f}.png",animation=d,frame=f) for d in ("down","left","right","up") for f in range(4)]
            result.append(validate(dict(id=f"pack_{pack}_{kind}_{name}",rows=4,cols=4,width=w,height=h,category="animation",pack=pack,fps=8,style=style.strip()+" "+template.strip(),cells=cells)))
            continue
        if kind=="vfx":variants=("anticipation","build","peak","fade")
        if kind=="ui":variants=("normal","hover","pressed","disabled")
        cells=[dict(name=f"{subject} — {v}",path=f"assets/sprites/generated/packs/{pack}/{kind}/{name}_{v}.png",variant=v) for v in variants]
        result.append(validate(dict(id=f"pack_{pack}_{kind}_{name}",rows=2,cols=2,width=w,height=h,category=kind,pack=pack,style=style.strip()+" "+template.strip()+" Crisp pixel edges, no text or logo.",cells=cells)))
    return result

def pack_summary(reg):
    result={}
    for row in reg.rows():
        spec=json.loads(row["spec"]);pack=spec.get("pack")
        if not pack:continue
        info=result.setdefault(pack,{"sheets":0,"cells":0,"pending":0,"review":0,"approved":0,"exported":0})
        info["sheets"]+=1;info["cells"]+=len(spec["cells"]);info[row["status"]]+=1
    return result
