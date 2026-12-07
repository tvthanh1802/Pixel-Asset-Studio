"""Production planning and read-only project audit."""
import json
from pathlib import Path
from src.factory.planner import production_plan, animation_plan, tileset_plan, portrait_plan
from src.core.registry import safe_path

def factory_plan():
    result=production_plan()
    for role in ("farmer","smith","merchant","healer","ranger","miner","fisher","scholar","guard","herbalist","cook","traveler","carpenter","tailor","potter","beekeeper","baker","librarian","sailor","musician"):
        for variant in ("young","adult","elder"):
            name=f"{role} {variant}"
            result.extend(portrait_plan(name,f"Original {variant} {role}, cozy fantasy"))
            for action in ("walk","idle","run","use tool","cast spell","attack","hurt","celebrate"):
                result.extend(animation_plan(name,action))
    for biome in ("meadow","river","mountain","desert","swamp","forest","cavern","coast"):
        for terrain in ("ground","path","water","rock","moss","sand","snow","clay"):
            result.extend(tileset_plan(f"{biome} {terrain}"))
    unique={}
    for sheet in result:unique.setdefault(sheet["id"],sheet)
    return list(unique.values())

def audit_project(reg, project):
    root=Path(project).resolve()
    if not (root/"project.godot").is_file():raise ValueError("Select Godot project root")
    report={"project":str(root),"existing":0,"missing":0,"conflicts":0,"entries":[]}
    for row in reg.rows():
        spec=json.loads(row["spec"])
        for i,c in enumerate(spec["cells"]):
            p=(root/safe_path(c["path"])).resolve()
            if not p.is_relative_to(root):raise ValueError("Unsafe path")
            source=reg.root/"review"/row["id"]/f"{i:04d}.png"
            state="missing"
            if p.is_file():
                state="existing" if not source.is_file() or p.read_bytes()==source.read_bytes() else "conflicts"
            report[state]+=1
            report["entries"].append({"sheet":row["id"],"path":c["path"],"state":state,"status":row["status"]})
    return report
