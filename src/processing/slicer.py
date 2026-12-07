"""Explicit grid slicing with optional alpha bounds and source validation."""
import io
from PIL import Image
from src.core.registry import MAX_IMAGE

def open_source(raw):
    if len(raw)>MAX_IMAGE:raise ValueError("Image exceeds 32 MB")
    with Image.open(io.BytesIO(raw)) as im:
        if im.format not in ("PNG","JPEG","WEBP") or im.width*im.height>32_000_000:raise ValueError("Unsupported image or dimensions")
        return im.convert("RGBA")

def grid_regions(im,rows,cols,margin_x=0,margin_y=0,gap_x=0,gap_y=0,trim=False):
    if any(type(v)!=int for v in (rows,cols,margin_x,margin_y,gap_x,gap_y)) or not 1<=rows<=32 or not 1<=cols<=32 or min(margin_x,margin_y,gap_x,gap_y)<0:
        raise ValueError("Invalid grid settings")
    w=im.width-2*margin_x-(cols-1)*gap_x
    h=im.height-2*margin_y-(rows-1)*gap_y
    if w<=0 or h<=0 or w%cols or h%rows:raise ValueError("Grid does not divide evenly; adjust margin/gap")
    w//=cols;h//=rows;boxes=[]
    for y in range(rows):
        for x in range(cols):
            a=margin_x+x*(w+gap_x);b=margin_y+y*(h+gap_y)
            box=(a,b,a+w,b+h)
            bounds=im.crop(box).convert("RGBA").getchannel("A").getbbox()
            if not bounds:raise ValueError(f"Empty cell {len(boxes)+1}")
            if trim:box=(a+bounds[0],b+bounds[1],a+bounds[2],b+bounds[3])
            boxes.append(box)
    return boxes
