"""Offline tile sandbox: exact pixel composition, directional animation and grid collision."""
from pathlib import Path
from PIL import Image
from src.processing.animation import tracks
from src.quality.acceptance import checked_path

DIRECTIONS={"down":(0,1),"up":(0,-1),"left":(-1,0),"right":(1,0)}

def load_sheet(reg,sid,category,size):
    row,spec=reg.get(sid)
    if row["status"] not in ("review","approved","exported") or spec.get("category")!=category:
        raise ValueError("Choose a sheet with imported images")
    if (spec["width"],spec["height"])!=size:raise ValueError("Wrong pixel dimensions")
    images=[]
    for i in range(len(spec["cells"])):
        p=checked_path(reg.root,f"review/{sid}/{i:04d}.png")
        with Image.open(p) as im:
            if im.format!="PNG" or im.size!=size:raise ValueError("Invalid frame")
            images.append(im.convert("RGBA"))
    return spec,images

class Sandbox:
    def __init__(self,tiles,blocked,frames,animation,width=12,height=12):
        if type(width)!=int or type(height)!=int or not 2<=width<=32 or not 2<=height<=32:raise ValueError("Map size 2–32")
        if not tiles or any(im.size!=(16,16) for im in tiles):raise ValueError("Expected 16×16 tiles")
        if not frames or any(im.size!=(16,32) for im in frames):raise ValueError("Expected 16×32 character")
        self.tiles=tiles;self.frames=frames;self.blocked=set(blocked)
        if any(type(i)!=int or not 0<=i<len(tiles) for i in self.blocked):raise ValueError("Invalid collision index")
        if len(animation["cells"])!=len(frames):raise ValueError("Frame count mismatch")
        self.tracks=tracks(animation)
        if not set(DIRECTIONS)<=self.tracks.keys():raise ValueError("Animation needs down, up, left, right")
        self.fps=animation.get("fps",8)
        self.width=width;self.height=height;self.direction="down";self.elapsed=0;self.frame=0
        free=next((i for i in range(len(tiles)) if i not in self.blocked),None)
        if free is None:raise ValueError("No walkable tile")
        self.layout=[[free]*width for _ in range(height)]
        self.position=(width//2,height//2)
    def paint(self,x,y,index):
        if any(type(v)!=int for v in (x,y,index)) or not 0<=x<self.width or not 0<=y<self.height or not 0<=index<len(self.tiles):raise ValueError("Invalid tile")
        if (x,y)==self.position and index in self.blocked:raise ValueError("Cannot block player tile")
        self.layout[y][x]=index
    def move(self,direction):
        dx,dy=DIRECTIONS[direction]
        if self.direction!=direction:self.direction=direction;self.frame=0;self.elapsed=0
        x,y=self.position;nx,ny=x+dx,y+dy
        if not 0<=nx<self.width or not 0<=ny<self.height or self.layout[ny][nx] in self.blocked:return False
        self.position=(nx,ny);return True
    def tick(self,ms,moving):
        if not 0<=ms<=1000:raise ValueError("Invalid elapsed time")
        if not moving:self.frame=0;self.elapsed=0;return
        track=self.tracks[self.direction];self.elapsed+=ms
        while self.elapsed>=track[self.frame][2]*1000/self.fps:
            self.elapsed-=track[self.frame][2]*1000/self.fps
            self.frame=(self.frame+1)%len(track)
    def draw(self,collision=False):
        out=Image.new("RGBA",(self.width*16,self.height*16),"#30443d")
        for y,row in enumerate(self.layout):
            for x,i in enumerate(row):out.alpha_composite(self.tiles[i],(16*x,16*y))
        if collision:
            from PIL import ImageDraw
            overlay=Image.new("RGBA",out.size);d=ImageDraw.Draw(overlay)
            for y,row in enumerate(self.layout):
                for x,i in enumerate(row):
                    if i in self.blocked:d.rectangle((16*x,16*y,16*x+15,16*y+15),fill=(230,70,30,80),outline=(255,160,80,255))
            out.alpha_composite(overlay)
        x,y=self.position;idx=self.tracks[self.direction][self.frame][1]
        out.alpha_composite(self.frames[idx],(16*x,16*y-16))
        return out
    def load_layout(self,layout,position):
        if not isinstance(layout,list) or len(layout)!=self.height or any(not isinstance(r,list) or len(r)!=self.width for r in layout):raise ValueError("Invalid layout")
        if any(type(i)!=int or not 0<=i<len(self.tiles) for r in layout for i in r):raise ValueError("Invalid tile index")
        if not isinstance(position,(list,tuple)) or len(position)!=2 or any(type(v)!=int for v in position):raise ValueError("Invalid position")
        x,y=position
        if not 0<=x<self.width or not 0<=y<self.height or layout[y][x] in self.blocked:raise ValueError("Invalid spawn")
        self.layout=[r.copy() for r in layout];self.position=(x,y);self.tick(0,False)
