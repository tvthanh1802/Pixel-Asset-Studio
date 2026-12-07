"""Independent release verification, including metadata-to-PNG consistency."""
import argparse,json,zipfile
from PIL import Image
from src.release.bundle import verify_bundle
from src.release.updates import asset_entries,inspect_update
from src.core.registry import safe_path

def verify_release(source,project=None):
    with open(source,"rb") as f:
        manifest=verify_bundle(f);entries=asset_entries(manifest)
        metadata=[n for n in entries if n.endswith(".json")]
        seen=set();errors=[]
        with zipfile.ZipFile(f) as z:
            for n in metadata:
                try:
                    if z.getinfo(n).file_size>4*1024**2:raise ValueError("Metadata too large")
                    m=json.loads(z.read(n));w,h=m["cell_size"]
                    if type(w)!=int or type(h)!=int or not 1<=w<=512 or not 1<=h<=512:raise ValueError("Invalid dimensions")
                    if n.rsplit("/",1)[-1]!=m["sheet_id"].lower()+".json":raise ValueError("Sheet ID mismatch")
                    if not m["cells"]:raise ValueError("Empty metadata")
                    for c in m["cells"]:
                        p=safe_path(c["path"])
                        if p not in entries or c["resource"]!="res://"+p:raise ValueError("Missing or invalid resource: "+p)
                        if p in seen:raise ValueError("Duplicate resource: "+p)
                        with z.open(p) as raw,Image.open(raw) as im:
                            if im.format!="PNG" or im.size!=(w,h):raise ValueError("Wrong format/size: "+p)
                            if not im.convert("RGBA").getchannel("A").getbbox():raise ValueError("Empty sprite: "+p)
                        seen.add(p)
                except Exception as e:errors.append(n+": "+str(e))
            for n in entries:
                if n.endswith(".png") and n not in seen:errors.append("Unmapped PNG: "+n)
                if n.endswith(".tres") and n[:-5]+".json" not in entries:errors.append("Unmapped TRES: "+n)
        update=inspect_update(f,project) if project else None
    return {"version":1020,"release":manifest["release"],"checksum_pass":True,"metadata_pass":bool(metadata) and not errors,"errors":errors,"png_count":len(seen),"metadata_count":len(metadata),"godot":update,"installed_match":bool(update) and not any(update["counts"][k] for k in ("new","conflict","unsafe")) and bool(metadata) and not errors}

def main():
    p=argparse.ArgumentParser();p.add_argument("bundle");p.add_argument("--project");args=p.parse_args()
    try:
        r=verify_release(args.bundle,args.project);print(json.dumps(r,ensure_ascii=True,indent=2))
        return 0 if r["metadata_pass"] and (not args.project or r["installed_match"]) else 1
    except Exception as e:print("Verification failed:",e);return 1
if __name__=="__main__":raise SystemExit(main())
