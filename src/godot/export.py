"""Godot 4 text resource writer, no scene modifications."""
import json
from collections import defaultdict

def sprite_frames(spec):
    if spec.get("category")!="animation":raise ValueError("Not an animation sheet")
    from src.processing.animation import tracks
    tracks(spec)
    groups=defaultdict(list)
    lines=[f'[gd_resource type="SpriteFrames" load_steps={len(spec["cells"])+1} format=3]',""]
    for i,c in enumerate(spec["cells"],1):
        lines.append(f'[ext_resource type="Texture2D" path="res://{c["path"]}" id="{i}"]')
        groups[c["animation"]].append((c.get("timeline_frame",c["frame"]),i,c.get("duration",1.0)))
    lines.extend(["","[resource]","animations = ["])
    blocks=[]
    for direction,frames in groups.items():
        frames.sort()
        if [f for f,_,_ in frames]!=list(range(len(frames))):raise ValueError("Invalid frame sequence")
        entries=", ".join('{"duration": '+str(float(d))+', "texture": ExtResource("'+str(i)+'")}' for _,i,d in frames)
        blocks.append('{"frames": ['+entries+'], "loop": true, "name": &'+json.dumps(direction)+', "speed": '+str(float(spec.get("fps",8)))+'}')
    lines.append(",\n".join(blocks));lines.append("]")
    return "\n".join(lines)+"\n"
