"""Local map layouts and item data; no automatic changes to the game project."""
import json,re
from PIL import Image

def edge_score(a,b,axis):
    w,h=a.size
    if a.size!=b.size:raise ValueError("Tile sizes differ")
    if axis=="left":x,y=a.crop((w-1,0,w,h)),b.crop((0,0,1,h))
    elif axis=="top":x,y=a.crop((0,h-1,w,h)),b.crop((0,0,w,1))
    else:raise ValueError("Invalid axis")
    return sum(abs(i-j) for i,j in zip(x.convert("RGBA").tobytes(),y.convert("RGBA").tobytes()))

def auto_layout(images, width=8,height=8,seed=0):
    """Greedy edge matching, not a semantic terrain or Godot terrain solver."""
    if not images or not 1<=width<=32 or not 1<=height<=32:raise ValueError("Invalid map size")
    if not 0<=seed<len(images):raise ValueError("Unknown starting tile")
    if len(images)>256:raise ValueError("Maximum 256 tiles")
    from functools import lru_cache
    @lru_cache(maxsize=None)
    def score(a,b,axis):return edge_score(images[a],images[b],axis)
    rows=[]
    for y in range(height):
        row=[]
        for x in range(width):
            if not x and not y:row.append(seed);continue
            row.append(min(range(len(images)),key=lambda i:((score(row[-1],i,"left") if x else 0)+(score(rows[-1][x],i,"top") if y else 0),i)))
        rows.append(row)
    return rows

def atomic_json(path,data):
    tmp=path.with_suffix(".tmp");tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8");tmp.replace(path)

def item_db(root):
    path=root/"items.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}

def save_item(root,item):
    from src.core.registry import safe_path
    item=dict(item)
    if not re.fullmatch(r"[a-z0-9_-]{1,80}",item["id"]):raise ValueError("Item ID: lowercase ASCII, digits, _ or -")
    if not item["name"].strip():raise ValueError("Name required")
    if type(item["price"]) is not int or not 0<=item["price"]<=1_000_000:raise ValueError("Invalid price")
    if item["rarity"] not in ("common","uncommon","rare","epic","legendary"):raise ValueError("Invalid rarity")
    if item["category"] not in ("material","food","tool","equipment","seed","quest","other"):raise ValueError("Invalid category")
    safe_path(item["icon"])
    db=item_db(root);db[item["id"]]=item;atomic_json(root/"items.json",db)
    return item
