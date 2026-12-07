"""Explicit, reversible cell processing and quality checks."""
from PIL import Image
import hashlib
from collections import deque

def remove_border_background(im, tolerance=12):
    im=im.convert("RGBA");w,h=im.size; pixels=im.load(); color=pixels[0,0]
    seeds=[(x,y) for x in range(w) for y in (0,h-1)]+[(x,y) for y in range(h) for x in (0,w-1)]
    queue=deque(seeds);seen=set()
    while queue:
        x,y=queue.popleft()
        if (x,y) in seen or not (0<=x<w and 0<=y<h):continue
        seen.add((x,y));p=pixels[x,y]
        if p[3] and max(abs(p[i]-color[i]) for i in range(3))>tolerance:continue
        pixels[x,y]=(0,0,0,0)
        queue.extend(((x-1,y),(x+1,y),(x,y-1),(x,y+1)))
    return im

def quality(images):
    report=[];seen={}
    for i,im in enumerate(images):
        im=im.convert("RGBA");alpha=im.getchannel("A");digest=hashlib.sha256(im.tobytes()).hexdigest()
        if not alpha.getbbox():report.append(f"Ô {i+1}: trống")
        if alpha.getextrema()==(255,255):report.append(f"Ô {i+1}: nền hoàn toàn đục")
        if digest in seen:report.append(f"Ô {i+1}: trùng ô {seen[digest]+1}")
        seen[digest]=i
    return report
