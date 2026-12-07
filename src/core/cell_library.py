"""Cell-level catalog for large workspaces; bounded thumbnail loading."""
import json
from collections import Counter
from pathlib import Path
from PIL import Image
from src.core.registry import validate
from src.quality.acceptance import checked_path

class CellLibrary:
    def __init__(self, reg):
        self.root=reg.root
        self.rows=[]
        for row in reg.rows():
            spec=validate(json.loads(row["spec"]))
            for i,c in enumerate(spec["cells"]):
                item=dict(sheet=row["id"],index=i,name=c["name"],path=c["path"],
                          pack=spec.get("pack",""),category=spec.get("category","sprite"),
                          status=row["status"],width=spec["width"],height=spec["height"])
                item["search"]=" ".join(str(v) for v in item.values()).casefold()
                self.rows.append(item)
    def facets(self):
        return {k:sorted({r[k] for r in self.rows}) for k in ("pack","category","status")}
    def select(self,query="",pack=None,category=None,status=None):
        tokens=query.casefold().split()
        return [{k:v for k,v in row.items() if k!="search"} for row in self.rows
                if all(value is None or row[key]==value for key,value in (("pack",pack),("category",category),("status",status)))
                and all(t in row["search"] for t in tokens)]
    def page(self,query="",pack=None,category=None,status=None,page=0,size=24):
        if type(size) is not int or not 1<=size<=100:raise ValueError("Page size 1–100")
        rows=self.select(query,pack,category,status)
        pages=max(1,(len(rows)+size-1)//size);page=max(0,min(page,pages-1))
        return dict(rows=rows[page*size:(page+1)*size],total=len(rows),page=page,pages=pages,
                    counts=dict(Counter(r["status"] for r in rows)))
    def thumbnail(self,row,size=64):
        if type(size) is not int or not 16<=size<=256:raise ValueError("Thumbnail size 16–256")
        if row["status"]=="pending":return None
        try:
            p=checked_path(self.root,f'review/{row["sheet"]}/{row["index"]:04d}.png')
            with Image.open(p) as im:
                if im.format!="PNG" or im.size!=(row["width"],row["height"]):return None
                image=im.convert("RGBA")
            # Integer magnification keeps pixel edges sharp; shrink only if necessary.
            ratio=min(size/image.width,size/image.height)
            scale=max(1,int(ratio)) if ratio>=1 else ratio
            image=image.resize((max(1,int(image.width*scale)),max(1,int(image.height*scale))),Image.Resampling.NEAREST)
            canvas=Image.new("RGBA",(size,size));canvas.alpha_composite(image,((size-image.width)//2,(size-image.height)//2))
            return canvas
        except (ValueError,OSError):return None
    def export(self,dest,**filters):
        rows=self.select(**filters)
        with Path(dest).open("x",encoding="utf-8") as f:
            json.dump({"schema":1,"count":len(rows),"assets":rows},f,ensure_ascii=False,indent=2)
        return len(rows)
