"""V11: deterministic asset direction from explicit design requirements."""
import json
from src.factory.planner import animation_plan, portrait_plan, tileset_plan
from src.factory.packs import library, pack_plan, key
from src.core.registry import validate

PRIORITIES=("P0","P1","P2")
TEMPLATE="""# PixelFantasy demo requirements
ASSET | P0 | greenhaven | building | seed_study | greenhaven
ASSET | P0 | greenhaven | tileset | village_path | greenhaven
ASSET | P0 | meadow | animation | wanderer:walk | meadow
ASSET | P1 | mistwood | creature | moss_fox | mistwood
ASSET | P1 | greenhaven | portrait | Elara:green cloak, warm smile | bright_cozy
ASSET | P2 | ruins | vfx | rune_pulse | aether_ruins
"""

def compile_design(text,root):
    """Explicit requirements only; no invented interpretation of free-form prose."""
    styles=library(root); entries={}
    for n,line in enumerate(text.splitlines(),1):
        line=line.strip().removeprefix("- ").strip()
        if not line.startswith("ASSET |"):continue
        try:
            parts=[x.strip() for x in line.split("|")]
            if len(parts)!=6:raise ValueError("Expected six fields")
            _,priority,pack,kind,subject,style=parts
            if priority not in PRIORITIES or style not in styles["styles"]:raise ValueError("Unknown priority/style")
            key(pack)
            if len(pack)>28 or not subject or len(subject)>400:raise ValueError("Invalid pack or subject")
            if kind in ("animation","portrait"):
                actor,detail=map(str.strip,subject.split(":",1))
                if not actor or not detail:raise ValueError("Expected name:detail")
                specs=animation_plan(actor,detail) if kind=="animation" else portrait_plan(actor,detail)
            elif kind=="tileset":specs=tileset_plan(subject)
            else:specs=pack_plan(pack,kind,[subject],styles["styles"][style],styles["templates"].get(kind,""))
            for s in specs:
                if kind in ("animation","portrait","tileset"):
                    s["id"]="dir_"+pack+"_"+s["id"]
                    s["pack"]=pack
                    s["style"]+= " "+styles["styles"][style]
                    for c in s["cells"]:
                        c["path"]=c["path"].replace("/generated/","/generated/director/"+pack+"/",1)
                s=validate(s);sid=s["id"].lower()
                if sid in entries:
                    if entries[sid]["spec"]!=s:raise ValueError("Conflicting requirement")
                    if PRIORITIES.index(priority)<PRIORITIES.index(entries[sid]["priority"]):entries[sid]["priority"]=priority
                else:entries[sid]={"spec":s,"priority":priority}
        except (ValueError,KeyError) as e:raise ValueError(f"Line {n}: {e}") from e
    if not entries:raise ValueError("No ASSET rows")
    paths=set()
    for e in entries.values():
        for c in e["spec"]["cells"]:
            if c["path"] in paths:raise ValueError("Duplicate output path")
            paths.add(c["path"])
    return sorted(entries.values(),key=lambda e:PRIORITIES.index(e["priority"]))

def audit(reg,entries):
    existing={r["id"].lower():r for r in reg.rows()}
    paths={c["path"]:r["id"] for r in existing.values() for c in json.loads(r["spec"])["cells"]}
    result=[]
    for e in entries:
        s=e["spec"];old=existing.get(s["id"].lower())
        if old:
            state=old["status"] if json.loads(old["spec"])==s else "conflict"
        else:state="conflict" if any(c["path"] in paths for c in s["cells"]) else "new"
        result.append({**e,"state":state})
    return result

def apply_plan(reg,entries):
    rows=audit(reg,entries)
    if any(r["state"]=="conflict" for r in rows):raise ValueError("Resolve conflicts before importing")
    reg.load_plan([r["spec"] for r in rows if r["state"]=="new"])
    return [r["spec"]["id"] for r in rows if r["state"] in ("new","pending")]
