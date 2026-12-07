"""Original pixel-art production tools; no automatic semantic identification."""
import json
from collections import Counter, deque
from PIL import Image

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
