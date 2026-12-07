"""Offline end-to-end smoke check using isolated synthetic fixtures."""
import io,json,tempfile,zipfile
from pathlib import Path
from PIL import Image
from src.core.registry import Registry
from src.factory.planner import animation_plan
from src.core.operations import Queue,snapshot,restore_snapshot
from src.release.bundle import release_bundle
from src.release.verify import verify_release
from src.quality.acceptance import acceptance_report
from src.godot.bridge import export_catalog,export_addon,ADDON
from src.core.catalog import snapshot_catalog,compare_catalogs

def require(condition,message):
    if not condition:raise RuntimeError(message)

def run_smoke():
    steps=[]
    stage="setup"
    try:
        with tempfile.TemporaryDirectory(prefix="pixel-smoke-") as d:
            root=Path(d);game=root/"game";game.mkdir()
            (game/"project.godot").write_text('[application]\nconfig/name="SmokeTest"\n')
            reg=Registry(root/"workspace")
            try:
                stage="Plan and queue"
                spec=animation_plan("SmokeHero","walk")[0];sid=spec["id"]
                reg.load_plan([spec]);q=Queue(reg);batch=q.create([sid],"Muse")
                before=snapshot_catalog(reg);require(q.begin(batch,sid),"Cannot start queue")
                steps.append(stage)
                stage="Synthetic image import and QC"
                w,h=spec["width"],spec["height"]
                im=Image.new("RGBA",(w*spec["cols"],h*spec["rows"]))
                for i in range(len(spec["cells"])):
                    x=(i%spec["cols"])*w;y=(i//spec["cols"])*h
                    im.paste((50+i*8,100,160,255),(x+2,y+2,x+w-2,y+h-2))
                buf=io.BytesIO();im.save(buf,format="PNG")
                reg.ingest(sid,buf.getvalue());q.finish(batch,sid);reg.approve(sid)
                require(reg.get(sid)[0]["status"]=="approved","Approval failed")
                steps.append(stage)
                stage="Godot export and release verification"
                reg.export(sid,game)
                bundle=root/"release.zip";release_bundle(reg,bundle,"V200-smoke",project=game)
                require(verify_release(bundle,game)["installed_match"],"Release mismatch")
                require(acceptance_report(reg,game)["static_pass"],"Acceptance failed")
                steps.append(stage)
                stage="Snapshot and editor bridge"
                require(compare_catalogs(before,snapshot_catalog(reg))["counts"]["changed"]==len(spec["cells"]),"Snapshot mismatch")
                catalog=root/"catalog.json";export_catalog(reg,game,catalog)
                require(all(x["state"]=="match" for x in json.loads(catalog.read_text())["assets"]),"Catalog mismatch")
                addon=root/"addon.zip";export_addon(addon)
                with zipfile.ZipFile(addon) as z:require(set(z.namelist())=={ADDON+"plugin.cfg",ADDON+"bridge.gd"},"Addon mismatch")
                steps.append(stage)
                stage="Backup and restore"
                backup=root/"backup.zip";snapshot(reg,backup);restore_snapshot(backup,root/"restored")
                restored=Registry(root/"restored")
                try:require(compare_catalogs(snapshot_catalog(reg),snapshot_catalog(restored))["counts"].get("unchanged")==len(spec["cells"]),"Restore mismatch")
                finally:restored.db.close()
                steps.append(stage)
                stage="Detect changed game file"
                p=game/spec["cells"][0]["path"];p.write_bytes(b"smoke-conflict")
                require(acceptance_report(reg,game)["counts"].get("conflict")==1,"Conflict not detected")
                require(p.read_bytes()==b"smoke-conflict","Unexpected overwrite")
                steps.append(stage)
            finally:reg.db.close()
        return {"version":"V200.0 RC","passed":True,"steps":steps,"live_ai":False,"godot_runtime":False}
    except Exception as e:
        return {"version":"V200.0 RC","passed":False,"steps":steps,"failed_stage":stage,"error":str(e),"live_ai":False,"godot_runtime":False}

if __name__=="__main__":
    result=run_smoke();print(json.dumps(result,ensure_ascii=True,indent=2));raise SystemExit(0 if result["passed"] else 1)
