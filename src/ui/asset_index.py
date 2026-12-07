import tkinter as tk
from tkinter import ttk,messagebox
from PIL import Image,ImageTk
from src.core.asset_index import AssetIndex,sheet_detail
from src.ui.visual import checker
from src.ui.theme import STATES
from src.core.operations import catalog_page
from src.ui.provider_assets import export_report
from src.ui.release_bundle import release_window
from src.ui.release_updates import release_center
from src.ui.design_director import director_window

def unified_window(app):
    win=tk.Toplevel(app.root);win.title("Unified Asset Studio");win.geometry("1260x760");win.minsize(900,580);win.transient(app.root);win.grab_set()
    ttk.Label(win,text="Unified Asset Studio",style="Title.TLabel").pack(anchor="w",padx=12,pady=10)
    top=ttk.Frame(win,padding=8);top.pack(fill="x")
    index=AssetIndex(app.registry);facets=index.facets();q=tk.StringVar()
    ttk.Label(top,text="Tìm ID / tên / đường dẫn").pack(side="left");ttk.Entry(top,textvariable=q,width=25).pack(side="left",padx=4)
    combos={}
    for k,label in (("pack","Pack"),("category","Loại"),("status","Trạng thái")):
        ttk.Label(top,text=label).pack(side="left",padx=4)
        c=ttk.Combobox(top,state="readonly",width=14,values=["Tất cả",*[v or "(Không pack)" for v in facets[k]]]);c.current(0);c.pack(side="left");combos[k]=c
    summary=tk.StringVar();ttk.Label(win,textvariable=summary,style="Muted.TLabel").pack(anchor="w",padx=12)
    pane=ttk.Panedwindow(win,orient="horizontal");pane.pack(fill="both",expand=True,padx=12,pady=8)
    left=ttk.Frame(pane);right=ttk.Frame(pane,padding=8);pane.add(left,weight=3);pane.add(right,weight=2)
    tree=ttk.Treeview(left,columns=("status","category","cells"),show="tree headings",selectmode="browse")
    tree.heading("#0",text="Atlas");tree.column("#0",width=240)
    for k,label,w in (("status","Trạng thái",90),("category","Loại",90),("cells","Ô",50)):tree.heading(k,text=label);tree.column(k,width=w)
    scroll=ttk.Scrollbar(left,command=tree.yview);tree.configure(yscrollcommand=scroll.set);scroll.pack(side="right",fill="y");tree.pack(fill="both",expand=True)
    title=tk.StringVar(value="Chọn atlas");ttk.Label(right,textvariable=title,wraplength=400).pack(anchor="w")
    preview=ttk.Label(right,text="Chưa có ảnh");preview.pack(pady=8)
    tabs=ttk.Notebook(right);tabs.pack(fill="both",expand=True)
    mapping=tk.Text(tabs,wrap="word",height=8);prompt=tk.Text(tabs,wrap="word",height=8);tabs.add(mapping,text="Mapping PNG");tabs.add(prompt,text="Prompt")
    state={"page":0}
    def filterval(k):return None if combos[k].current()<=0 else facets[k][combos[k].current()-1]
    def detail(*_):
        preview.configure(image="",text="Chưa có ảnh");preview.photo=None
        for widget in (mapping,prompt):widget.delete("1.0","end")
        if not tree.selection():title.set("Chọn atlas");return
        sid=tree.selection()[0]
        try:
            data=sheet_detail(app.registry,sid,app.provider.get());title.set(f"{sid} · {data['width']}×{data['height']} px · {STATES[data['status']]}")
            mapping.insert("1.0","\n".join(f"{c['index']+1}. {c['name']}\n{c['path']}" for c in data["cells"]))
            prompt.insert("1.0",data["prompt"]+"\n"+str(data["error"] or ""))
            p=app.registry.root/"review"/sid/"atlas.png"
            if data["status"]!="pending" and p.is_file():
                with Image.open(p) as im:preview.photo=ImageTk.PhotoImage(checker(im,(360,240)))
                preview.configure(image=preview.photo,text="")
        except Exception as e:title.set(str(e))
    def refresh(reset=False):
        if reset:state["page"]=0
        r=index.page(q.get(),pack=filterval("pack"),category=filterval("category"),status=filterval("status"),page=state["page"])
        state["page"]=r["page"];tree.delete(*tree.get_children())
        for x in r["rows"]:tree.insert("","end",iid=x["id"],text=x["id"],values=(STATES[x["status"]],x["category"],x["cells"]))
        summary.set(f"{r['total']} atlas · {r['cells']} ô · Trang {r['page']+1}/{r['pages']} · "+" · ".join(f"{STATES[k]}: {v}" for k,v in r["counts"].items()))
        if tree.get_children():tree.selection_set(tree.get_children()[0])
        detail()
    def turn(delta):state["page"]+=delta;refresh()
    def launch(fn):
        win.destroy();app.guard(fn)
    def use():
        if not tree.selection():return
        sid=tree.selection()[0];win.destroy();app.search.set(sid);app.filter.set("Tất cả");app.reset_page()
        _,_,pages,_=catalog_page(app.registry,sid)
        for page in range(pages):
            rows,_,_,_=catalog_page(app.registry,sid,page=page)
            if any(r["id"]==sid for r,_ in rows):
                app.page=page;app.refresh();app.tree.selection_set(sid);app.preview();break
    def copy():
        if tree.selection():app.root.clipboard_clear();app.root.clipboard_append(sheet_detail(app.registry,tree.selection()[0],app.provider.get())["prompt"])
    bottom=ttk.Frame(win,padding=8);bottom.pack(fill="x")
    for label,fn in [("◀",lambda:turn(-1)),("▶",lambda:turn(1)),("Mở atlas",use),("Copy prompt",copy),("Asset Director",lambda:launch(lambda:director_window(app))),("QC",lambda:launch(lambda:export_report(app,"ready"))),("Release",lambda:launch(lambda:release_window(app))),("Release Center",lambda:launch(lambda:release_center(app)))]:ttk.Button(bottom,text=label,command=fn).pack(side="left",padx=3)
    for c in combos.values():c.bind("<<ComboboxSelected>>",lambda _:refresh(True))
    q.trace_add("write",lambda *_:refresh(True));tree.bind("<<TreeviewSelect>>",detail);refresh()
