"""Versioned character production plans with explicit identity snapshots."""
import hashlib,json
from src.factory.planner import animation_plan,portrait_plan,slug
from src.core.registry import validate

ACTIONS=("idle","walk","run","attack","use tool","cast spell","hurt","celebrate")

def identity_plan(profile,actions,portrait=True,frames=4):
    name=profile["name"];key=slug(name)
    if not key or len(key)>40 or not profile["description"].strip():raise ValueError("Invalid profile")
    actions=list(dict.fromkeys(actions))
    if any(a not in ACTIONS for a in actions) or not actions and not portrait:raise ValueError("Choose valid actions")
    identity={k:str(profile.get(k,"")).strip() for k in ("name","description","palette","identity")}
    revision=hashlib.sha256(json.dumps(identity,sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:12]
    desc="; ".join(f"{k}: {v}" for k,v in identity.items() if v)
    sheets=portrait_plan(name,desc) if portrait else []
    for action in actions:sheets.extend(animation_plan(name,action,frames))
    for s in sheets:
        variant=revision if s["category"]!="animation" else revision+"_f"+str(frames)
        s["id"]="id_"+variant+"_"+s["id"]
        s["identity_revision"]=revision;s["character_identity"]=identity.copy()
        s["style"]+=" Preserve the following fixed character design across all sheets: "+desc+"."
        for c in s["cells"]:
            c["path"]=c["path"].replace("/generated/","/generated/identity/"+variant+"/",1)
        validate(s)
    return sheets
