"""Per-frame timing and directional playback; old specs retain their defaults."""
import json,math
from collections import defaultdict
from PIL import Image

def tracks(spec):
    if spec.get("category")!="animation":raise ValueError("Choose animation")
    fps=spec.get("fps",8)
    if type(fps) not in (int,float) or not math.isfinite(fps) or not 1<=fps<=30:raise ValueError("Invalid FPS")
    groups=defaultdict(list)
    for i,c in enumerate(spec["cells"]):
        d=c.get("duration",1.0)
        if type(d) not in (int,float) or not math.isfinite(d) or not .25<=d<=8:raise ValueError("Frame duration multiplier must be 0.25–8")
        groups[c["animation"]].append((c.get("timeline_frame",c["frame"]),i,d))
    for name,g in groups.items():
        g.sort()
        if [v[0] for v in g]!=list(range(len(g))):raise ValueError("Invalid frame order")
    return dict(groups)

def set_timing(reg,sid,fps,durations):
    row,s=reg.get(sid)
    if row["status"]!="review":raise ValueError("Only review sheets can be edited")
    if s.get("category")!="animation":raise ValueError("Choose animation")
    if len(durations)!=len(s["cells"]):raise ValueError("Duration count mismatch")
    s["fps"]=fps
    for c,d in zip(s["cells"],durations):c["duration"]=d
    tracks(s)
    with reg.db:reg.db.execute("UPDATE sheets SET spec=? WHERE id=?",(json.dumps(s,sort_keys=True,ensure_ascii=False),sid))

def export_gif(images,delays,destination):
    if not images or len(images)!=len(delays):raise ValueError("Invalid frames")
    with open(destination,"xb") as f:
        images[0].save(f,format="GIF",save_all=True,append_images=images[1:],duration=delays,loop=0,disposal=2)
