"""Tile previews and exact edge diagnostics (not semantic validation)."""
from PIL import Image

def tile_preview(images, layout):
    if not layout or not layout[0] or any(len(row)!=len(layout[0]) for row in layout):raise ValueError("Invalid grid")
    w,h=images[0].size
    if any(im.size!=(w,h) for im in images):raise ValueError("Inconsistent tile size")
    out=Image.new("RGBA",(len(layout[0])*w,len(layout)*h));warnings=[]
    for y,row in enumerate(layout):
        for x,i in enumerate(row):
            if not 0<=i<len(images):raise ValueError("Unknown tile")
            im=images[i].convert("RGBA");out.alpha_composite(im,(x*w,y*h))
            if x and list(images[row[x-1]].convert("RGBA").crop((w-1,0,w,h)).getdata())!=list(im.crop((0,0,1,h)).getdata()):warnings.append((x,y,"left"))
            if y and list(images[layout[y-1][x]].convert("RGBA").crop((0,h-1,w,h)).getdata())!=list(im.crop((0,0,w,1)).getdata()):warnings.append((x,y,"top"))
    return out,warnings

def tileset_resource(spec):
    if spec.get("category")!="tileset":raise ValueError("Not a tileset")
    lines=[f'[gd_resource type="TileSet" load_steps={2*len(spec["cells"])+1} format=3]',""]
    for i,c in enumerate(spec["cells"]):lines.append(f'[ext_resource type="Texture2D" path="res://{c["path"]}" id="{i+1}"]')
    for i,c in enumerate(spec["cells"]):
        lines.extend(["",f'[sub_resource type="TileSetAtlasSource" id="Atlas_{i}"]',f'texture = ExtResource("{i+1}")',f'texture_region_size = Vector2i({spec["width"]}, {spec["height"]})','0:0/0 = 0'])
    lines.extend(["","[resource]",f'tile_size = Vector2i({spec["width"]}, {spec["height"]})'])
    for i in range(len(spec["cells"])):lines.append(f'sources/{i} = SubResource("Atlas_{i}")')
    return "\n".join(lines)+"\n"
