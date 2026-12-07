"""Persistent character design profiles, independent of generated assets."""
import json,re,hashlib
from pathlib import Path
from PIL import Image
from src.factory.planner import animation_plan,portrait_plan,slug

def save_profile(reg, name, description, palette="", reference=None,identity=""):
    key=slug(name)
    if not key or len(key)>40 or not description.strip():raise ValueError("Invalid character profile")
    folder=reg.root/"characters";folder.mkdir(exist_ok=True)
    data={"name":name,"description":description,"palette":palette,"identity":identity.strip()}
    target=folder/(key+".json")
    if target.exists() and not reference:
        data.update({k:v for k,v in json.loads(target.read_text(encoding="utf-8")).items() if k=="reference"})
    if reference:
        with Image.open(reference) as im:
            if im.width*im.height>32_000_000:raise ValueError("Reference too large")
            image=im.convert("RGBA")
        filename=key+"_"+hashlib.sha256(image.tobytes()).hexdigest()[:12]+".png"
        image.save(folder/filename);data["reference"]=filename
    tmp=target.with_suffix(".tmp");tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8");tmp.replace(target)
    return data

def profiles(reg):
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted((reg.root/"characters").glob("*.json"))]

def character_plan(profile,action="walk"):
    name=profile["name"];desc=profile["description"]+"; palette: "+profile.get("palette","")
    if profile.get("identity"):desc+="; locked identity: "+profile["identity"]
    sheets=portrait_plan(name,desc)+animation_plan(name,action)
    sheets[1]["style"]+=" "+desc
    return sheets
