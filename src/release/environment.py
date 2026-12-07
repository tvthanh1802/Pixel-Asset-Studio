"""V10 release helpers: original themed plan, shared workspace, local service probe."""
import os,sys,socket
from pathlib import Path
from src.factory.packs import pack_plan, PRESETS, TEMPLATES

def studio_home():
    default=Path(sys.executable).parent if getattr(sys,"frozen",False) else Path(__file__).resolve().parents[2]
    root=Path(os.environ.get("PIXEL_STUDIO_HOME") or default).expanduser().resolve()
    root.mkdir(parents=True,exist_ok=True)
    return root

def pixelfantasy_plan():
    groups=[
        ("greenhaven","building","bakery forge windmill apothecary observatory inn greenhouse library"),
        ("greenhaven","interior","bed stool bookshelf oven counter lantern chest loom"),
        ("meadow","seasonal","pear_tree lavender sunflower berry_bush wheat_patch pumpkin_patch"),
        ("mistwood","seasonal","moonwillow glowfern mushroom_cluster thorn_bush"),
        ("mistwood","creature","moss_fox lantern_moth bark_guardian"),
        ("ancient_mine","interior","ore_cart copper_crate mining_lamp crystal_cluster"),
        ("ancient_mine","creature","crystal_beetle ember_mole"),
        ("aether_ruins","vfx","rune_pulse portal_bloom healing_spark frost_ring"),
        ("aether_ruins","building","archive gate shrine"),
        ("bright_cozy","ui","inventory crafting journal map settings heart mana coin"),
    ]
    return [spec for zone,kind,subjects in groups for spec in pack_plan(
        "pf_"+zone,kind,subjects.split(),PRESETS[zone],TEMPLATES[kind])]

def probe():
    result={}
    for label,port in (("Muse Gateway",1413),("ComfyUI",8188)):
        try:
            with socket.create_connection(("127.0.0.1",port),timeout=1):pass
            result[label]="TCP reachable (not an API or login test)"
        except OSError:result[label]="Not reachable"
    return result

if __name__=="__main__":
    plan=pixelfantasy_plan()
    print(f"PixelFantasy: {len(plan)} sheets, {sum(len(x['cells']) for x in plan)} planned cells")
    for label,state in probe().items():print(label+": "+state)
