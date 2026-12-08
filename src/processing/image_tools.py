"""Pixel tools: palette, regions, layers and reversible cell processing."""
from collections import Counter, deque
import json
from PIL import Image
import hashlib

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

BRIGHT_COZY = ("#233b31","#405946","#65845a","#92b86c","#c5d88c","#e7e9b8","#694b3b","#a06b46","#d6a46b","#f4d99c","#8d5363","#d78b8c","#537c91","#83b6bd","#dce9e5","#fff4db")

def palette_colors(values):
    from PIL import ImageColor
    colors=[ImageColor.getrgb(v) for v in values]
    if not 2<=len(colors)<=256 or any(len(c)!=3 for c in colors):raise ValueError("Palette: 2–256 RGB colors")
    return colors

def load_palette(root):
    p=root/"palette.json"
    values=json.loads(p.read_text(encoding="utf-8")) if p.exists() else list(BRIGHT_COZY)
    palette_colors(values)
    return values

def save_palette(root, values):
    palette_colors(values)
    p=root/"palette.json";tmp=p.with_suffix(".tmp")
    tmp.write_text(json.dumps(values),encoding="utf-8");tmp.replace(p)

def distance(a,b):return sum((x-y)**2 for x,y in zip(a,b))

def color_report(im, values, tolerance=30):
    colors=palette_colors(values)
    counts=Counter(p[:3] for p in im.convert("RGBA").getdata() if p[3]>0)
    total=sum(counts.values())
    out=sum(n for c,n in counts.items() if min(distance(c,x) for x in colors)>tolerance**2)
    return {"unique":len(counts),"visible":total,"outside":out,"match":round(100*(total-out)/total,1) if total else 0}

def remap_palette(im, values):
    colors=palette_colors(values);im=im.convert("RGBA");cache={}
    def pixel(p):
        if not p[3]:return p
        c=p[:3]
        if c not in cache:cache[c]=min(colors,key=lambda x:distance(c,x))
        return (*cache[c],p[3])
    im.putdata([pixel(p) for p in im.getdata()]);return im

def detect_regions(im, min_pixels=4):
    """Four-connected alpha components, ordered top to bottom then left. No guessing identity."""
    if im.width*im.height>4_000_000:raise ValueError("Resize source to at most 4 million pixels for detection")
    w,h=im.size;mask=bytearray(im.convert("RGBA").getchannel("A").tobytes())
    boxes=[]
    for i in range(len(mask)):
        if not mask[i]:continue
        mask[i]=0;q=deque([i]);x0=x1=i%w;y0=y1=i//w;n=0
        while q:
            j=q.popleft();x,y=j%w,j//w;n+=1
            x0=min(x0,x);x1=max(x1,x);y0=min(y0,y);y1=max(y1,y)
            for k in (j-1 if x else -1,j+1 if x<w-1 else -1,j-w if y else -1,j+w if y<h-1 else -1):
                if k>=0 and mask[k]:mask[k]=0;q.append(k)
        if n>=min_pixels:boxes.append((x0,y0,x1+1,y1+1))
    return sorted(boxes,key=lambda b:(b[1],b[0]))

def compose_layers(layers):
    """Aligned RGBA sheets, bottom to top; preserve dimensions and alpha."""
    if not layers:raise ValueError("Choose at least one layer")
    size=layers[0].size
    if any(im.size!=size for im in layers):raise ValueError("All layers must have the same dimensions")
    result=Image.new("RGBA",size)
    for im in layers:result.alpha_composite(im.convert("RGBA"))
    return result


def clean_sprite(image, size, tolerance=12, padding=1, anchor="bottom"):
    """Remove connected flat border background, crop and fit without distortion."""
    if not 0<=tolerance<=80 or anchor not in ("bottom","center"):
        raise ValueError("Invalid cleanup settings")
    w,h=size
    if type(padding) is not int or not 0<=padding<min(w,h)/2:
        raise ValueError("Invalid padding")
    im=image.convert("RGBA")
    # Existing transparency is preferable to destructive color guessing.
    if im.getchannel("A").getextrema()==(255,255):
        im=remove_border_background(im,tolerance)
    bounds=im.getchannel("A").getbbox()
    if not bounds:raise ValueError("Cleanup would remove the whole asset")
    im=im.crop(bounds)
    scale=min((w-2*padding)/im.width,(h-2*padding)/im.height)
    im=im.resize((max(1,round(im.width*scale)),max(1,round(im.height*scale))),Image.Resampling.NEAREST)
    canvas=Image.new("RGBA",(w,h))
    canvas.alpha_composite(im,((w-im.width)//2,h-padding-im.height if anchor=="bottom" else (h-im.height)//2))
    return canvas
