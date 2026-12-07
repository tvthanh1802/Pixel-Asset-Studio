"""Original PixelFantasy catalog and deterministic atlas plans."""
from itertools import product
import re

CATALOG = {
 "items": ("wood stone copper iron silver gold crystal clay coal amber jade obsidian".split(), "ore ingot shard polished".split()),
 "farming": ("carrot potato wheat turnip tomato strawberry pumpkin corn onion cabbage radish beet".split(), "seed sprout young mature harvested".split()),
 "nature": ("oak pine birch willow maple cedar fern mushroom clover lavender".split(), "spring summer autumn winter".split()),
 "tools": ("hoe axe pickaxe watering_can fishing_rod sword shield hammer".split(), "wood stone copper iron silver gold".split()),
}
def slug(s):
    return re.sub(r"[^a-z0-9]+","_",s.lower()).strip("_")

def catalog_plan(category="all"):
    result=[]
    for group,(names,variants) in CATALOG.items():
        if category not in ("all",group):continue
        cells=[{"name":f"{variant} {name.replace('_',' ')}","path":f"assets/sprites/generated/{group}/{name}_{variant}.png"} for name,variant in product(names,variants)]
        for i in range(0,len(cells),4):
            chunk=cells[i:i+4]
            result.append(dict(id=f"{group}_{i//4+1:03d}", rows=2 if len(chunk)==4 else 1,cols=2 if len(chunk)==4 else len(chunk),width=32,height=32,cells=chunk))
    return result

def animation_plan(character, action, frames=4):
    name=slug(character); act=slug(action)
    if not name or not act or not 2<=frames<=8:raise ValueError("Invalid animation")
    return [dict(id=f"anim_{name}_{act}",rows=4,cols=frames,width=16,height=32,category="animation",fps=8,
        style=f"Same original character in every cell: {character}. Consistent clothes, palette, proportions, anchored feet. Action: {action}.",
        cells=[dict(name=f"{character}, {action}, facing {d}, frame {f+1} of {frames}",path=f"assets/sprites/generated/characters/{name}/{act}_{d}_{f:02d}.png",animation=d,frame=f) for d in ("down","left","right","up") for f in range(frames)])]

def portrait_plan(character, description):
    name=slug(character)
    if not name: raise ValueError("Invalid character")
    return [dict(id=f"portrait_{name}",rows=2,cols=4,width=96,height=96,category="portrait",style=f"Original detailed anime dialogue portrait, Bright Cozy, same face and clothing: {description}",
        cells=[dict(name=f"{character}, {e} expression",path=f"assets/sprites/generated/portraits/{name}/{e}.png") for e in ("neutral","happy","sad","angry","surprised","concerned","curious","smiling")])]

def tileset_plan(terrain):
    name=slug(terrain)
    if not name:raise ValueError("Invalid terrain")
    variants=("center","north edge","east edge","south edge","west edge","northwest outer corner","northeast outer corner","southeast outer corner","southwest outer corner","northwest inner corner","northeast inner corner","southeast inner corner","southwest inner corner","horizontal path","vertical path","isolated tile")
    return [dict(id=f"terrain_{name}",rows=4,cols=4,width=16,height=16,category="tileset",
        style=f"Original Bright Cozy orthographic top-down 16-bit pixel terrain tiles for {terrain}, consistent scale and seamless edges. No text. ",
        cells=[dict(name=f"{terrain}, {v}",path=f"assets/tilesets/generated/{name}/{slug(v)}.png",terrain=v) for v in variants])]

EXPANSION = {
    "buildings": ("cottage barn forge mill inn library greenhouse shrine watchtower bridge stable workshop".split(), "spring summer autumn winter".split(),64,64),
    "furniture": ("chair table bed chest shelf lamp rug desk bench cupboard stool fireplace".split(), "oak birch walnut painted".split(),32,32),
    "food": ("bread soup stew pie tea salad jam cheese cake dumpling juice roast".split(), "simple hearty deluxe".split(),32,32),
    "decor": ("lantern banner fence gate planter fountain statue sign mailbox brazier arch well".split(), "wood stone copper floral".split(),32,32),
    "creatures": ("slime moth beetle rabbit fox deer owl frog turtle squirrel snail bat".split(), "idle walk hop".split(),32,32),
    "effects": ("spark heal frost flame wind leaf water dust lightning shield slash burst".split(), "small medium large".split(),32,32),
}
def production_plan():
    """Stable IDs; existing V0.6 catalog unchanged."""
    result=catalog_plan()
    for group,(names,variants,w,h) in EXPANSION.items():
        cells=[dict(name=f"{name} {variant}",path=f"assets/sprites/generated/{group}/{name}_{variant}.png") for name,variant in product(names,variants)]
        for i in range(0,len(cells),4):
            result.append(dict(id=f"production_{group}_{i//4+1:03d}",rows=2,cols=2,width=w,height=h,cells=cells[i:i+4]))
    for terrain in ("grass","dirt","sand","snow","stone","mud","shallow water","moss","forest path","cave floor"):
        result.extend(tileset_plan(terrain))
    for character in ("wanderer male","wanderer female","Elara","Garrick","Lyra","Alden"):
        for action in ("walk","idle","run","use tool","cast spell"):
            result.extend(animation_plan(character,action))
    return result
