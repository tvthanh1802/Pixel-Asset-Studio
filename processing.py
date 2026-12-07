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
        bounds=alpha.getbbox()
        if bounds and (bounds[2]-bounds[0])*(bounds[3]-bounds[1])<im.width*im.height*0.08:report.append(f"Ô {i+1}: vùng nội dung rất nhỏ")
        if bounds and alpha.getextrema()!=(255,255) and (bounds[0]==0 or bounds[1]==0 or bounds[2]==im.width or bounds[3]==im.height):report.append(f"Ô {i+1}: nội dung chạm mép, kiểm tra crop")
        if alpha.getextrema()==(255,255):report.append(f"Ô {i+1}: nền hoàn toàn đục")
        if digest in seen:report.append(f"Ô {i+1}: trùng ô {seen[digest]+1}")
        seen[digest]=i
    return report

def process_cell(im, colors=0, trim=False):
    """Optional palette reduction; preserve original alpha exactly."""
    im=im.convert("RGBA")
    if trim:
        bounds=im.getchannel("A").getbbox()
        if bounds:im=im.crop(bounds)
    if colors:
        if not 2<=colors<=256:raise ValueError("Palette must be 2–256 colors")
        alpha=im.getchannel("A")
        im=im.convert("RGB").quantize(colors=colors,dither=Image.Dither.NONE).convert("RGBA")
        im.putalpha(alpha)
    return im

def crop_from_display(start,end,origin,scale,size):
    if scale<=0:raise ValueError("Invalid scale")
    x1,x2=sorted((start[0],end[0]));y1,y2=sorted((start[1],end[1]))
    box=(max(0,round((x1-origin[0])/scale)),max(0,round((y1-origin[1])/scale)),min(size[0],round((x2-origin[0])/scale)),min(size[1],round((y2-origin[1])/scale)))
    if box[0]>=box[2] or box[1]>=box[3]:raise ValueError("Select a nonempty region")
    return box
