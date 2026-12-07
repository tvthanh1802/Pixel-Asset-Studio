"""Read-only indexed view of the existing production registry."""
import json
from collections import Counter
from src.core.registry import safe_path
from src.ai.provider_assets import provider_prompt

class AssetIndex:
    def __init__(self,reg):
        self.rows=[]
        for r in reg.rows():
            s=json.loads(r["spec"])
            item=dict(id=r["id"],pack=s.get("pack",""),category=s.get("category","sprite"),status=r["status"],cells=len(s["cells"]))
            item["search"]=" ".join([item["id"],item["pack"],item["category"],*(c["name"]+" "+c["path"] for c in s["cells"])]).casefold()
            self.rows.append(item)

    def facets(self):
        return {k:sorted({r[k] for r in self.rows}) for k in ("pack","category","status")}

    def page(self,query="",pack=None,category=None,status=None,page=0,size=50):
        if type(size) is not int or not 1<=size<=200:raise ValueError("Page size must be 1–200")
        tokens=query.casefold().split()
        rows=[r for r in self.rows if (pack is None or r["pack"]==pack) and (category is None or r["category"]==category) and (status is None or r["status"]==status) and all(t in r["search"] for t in tokens)]
        pages=max(1,(len(rows)+size-1)//size);page=max(0,min(page,pages-1))
        counts=Counter()
        for r in rows:counts[r["status"]]+=r["cells"]
        return dict(rows=[{k:v for k,v in r.items() if k!="search"} for r in rows[page*size:(page+1)*size]],total=len(rows),page=page,pages=pages,cells=sum(counts.values()),counts=dict(counts))

def sheet_detail(reg,sid,provider="Muse"):
    r,s=reg.get(sid)
    return dict(id=sid,status=r["status"],error=r["error"],prompt=provider_prompt(s,provider),cells=[dict(name=c["name"],path=safe_path(c["path"]),index=i) for i,c in enumerate(s["cells"])],width=s["width"],height=s["height"])
