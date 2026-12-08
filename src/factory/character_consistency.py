"""Versioned character production plans with explicit identity snapshots."""
import hashlib,json
from src.factory.planner import animation_plan,portrait_plan,slug
from src.core.registry import validate

ACTIONS=("idle","walk","run","attack","use tool","cast spell","hurt","celebrate")

def identity_plan(profile,actions,portrait=True,frames=4,reference_digest=None):
    name=profile["name"];key=slug(name)
    if not key or len(key)>40 or not profile["description"].strip():raise ValueError("Invalid profile")
    actions=list(dict.fromkeys(actions))
    if any(a not in ACTIONS for a in actions) or not actions and not portrait:raise ValueError("Choose valid actions")
    identity={k:str(profile.get(k,"")).strip() for k in ("name","description","palette","identity")}
    if reference_digest:identity["reference_digest"]=reference_digest
    revision=hashlib.sha256(json.dumps(identity,sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:12]
    desc="; ".join(f"{k}: {v}" for k,v in identity.items() if v and k!="reference_digest")
    sheets=portrait_plan(name,desc) if portrait else []
    for action in actions:sheets.extend(animation_plan(name,action,frames))
    for s in sheets:
        variant=revision if s["category"]!="animation" else revision+"_f"+str(frames)
        s["id"]="id_"+variant+"_"+s["id"]
        if reference_digest:
            s["reference_digest"]=reference_digest;s["reference_role"]="identity"
        s["identity_revision"]=revision;s["character_identity"]=identity.copy()
        s["style"]+=" Preserve the following fixed character design across all sheets: "+desc+"."
        for c in s["cells"]:
            c["path"]=c["path"].replace("/generated/","/generated/identity/"+variant+"/",1)
        validate(s)
    return sheets


def reference_identity_plan(reg,profile,actions,portrait=True,frames=4):
    """Freeze a user-provided character image, not a generic style sample."""
    from pathlib import Path
    from src.ai.references import store_reference
    from src.ai.reference_studio import layout_digest
    filename=profile.get("reference")
    digest=None
    if filename:
        if Path(filename).name!=filename:
            raise ValueError("Invalid character reference path")
        path=reg.root/"characters"/filename
        if path.is_symlink() or path.parent.is_symlink():
            raise ValueError("Unsafe character reference")
        digest=store_reference(reg.root,path)
    sheets=identity_plan(profile,actions,portrait,frames,digest)
    if digest:
        for spec in sheets:spec["layout_digest"]=layout_digest(reg.root,spec)
    return sheets
