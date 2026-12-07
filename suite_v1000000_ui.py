"""Unified navigation and catalog version comparison."""
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from suite_v1000000 import overview,snapshot_catalog,compare_catalogs,load_catalog,save_json
from library_v100000_ui import library_window
from production_v3000_ui import production_window_v3000
from integration_v2000_ui import integration_window
from acceptance_v10000_ui import acceptance_window
from bridge_v30000_ui import bridge_window

def suite_window(app):
    reg=app.registry
    win=tk.Toplevel(app.root);win.title("Production Suite V1000000");win.geometry("1040x700");win.transient(app.root)
    frame=ttk.Frame(win,padding=16);frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Production Suite · V1000000",style="Title.TLabel").pack(anchor="w")
    summary=tk.StringVar();ttk.Label(frame,textvariable=summary).pack(anchor="w",pady=8)
    nav=ttk.Frame(frame);nav.pack(fill="x")
    def navigate(fn):
        if reg is not app.registry:raise ValueError("Dự án đã thay đổi; mở lại Suite")
        fn(app)
    for label,fn in (("1. Asset Library",library_window),("2. Godot Integration",integration_window),("3. Production Control",production_window_v3000),("4. Acceptance",acceptance_window),("5. Editor Bridge",bridge_window)):
        ttk.Button(nav,text=label,command=lambda fn=fn:app.guard(lambda:navigate(fn))).pack(side="left",padx=3)
    tabs=ttk.Notebook(frame);tabs.pack(fill="both",expand=True,pady=12)
    progress=ttk.Frame(tabs,padding=8);diff=ttk.Frame(tabs,padding=8)
    tabs.add(progress,text="Tiến độ theo pack");tabs.add(diff,text="So sánh danh mục")
    def table(parent,cols):
        f=ttk.Frame(parent);f.pack(fill="both",expand=True)
        t=ttk.Treeview(f,columns=[c[0] for c in cols],show="headings")
        for k,label,w in cols:t.heading(k,text=label);t.column(k,width=w)
        s=ttk.Scrollbar(f,command=t.yview);t.configure(yscrollcommand=s.set);s.pack(side="right",fill="y");t.pack(fill="both",expand=True)
        return t
    groups=table(progress,[("pack","Pack",240),("total","Tổng",90),("pending","Chờ tạo",100),("review","Chờ duyệt",100),("approved","Đã duyệt",100),("exported","Đã xuất",100)])
    changes=table(diff,[("state","Thay đổi",100),("path","Đường dẫn",450),("fields","Trường thay đổi",240)])
    info=tk.StringVar(value="Chọn hai catalog để so sánh.");ttk.Label(diff,textvariable=info,wraplength=950).pack(anchor="w",pady=6)
    result=None;page=0
    def refresh():
        if reg is not app.registry:raise ValueError("Dự án đã thay đổi")
        p=overview(reg);summary.set(f"Tổng {p['total']:,} asset · "+", ".join(f"{k}: {v}" for k,v in sorted(p["counts"].items())))
        groups.delete(*groups.get_children())
        for x in p["packs"]:groups.insert("","end",values=(x["pack"] or "(Không pack)",x["total"],*(x["counts"].get(k,0) for k in ("pending","review","approved","exported"))))
    def save(data,name):
        dest=filedialog.asksaveasfilename(parent=win,defaultextension=".json",initialfile=name,filetypes=[("JSON","*.json")])
        if dest:save_json(data,dest)
    def snapshot():
        if reg is not app.registry:raise ValueError("Dự án đã thay đổi")
        save(snapshot_catalog(reg),"asset-snapshot.json")
    def render():
        nonlocal page
        rows=result["changes"];pages=max(1,(len(rows)+99)//100);page=max(0,min(page,pages-1))
        changes.delete(*changes.get_children())
        for r in rows[page*100:page*100+100]:changes.insert("","end",values=(r["state"],r["path"],", ".join(r["fields"])))
        info.set(f"Trang {page+1}/{pages} · {result['counts']} · So sánh hash: "+("Có" if result["content_comparison"] else "Không"))
    def compare():
        nonlocal result,page
        a=filedialog.askopenfilename(parent=win,title="Catalog cũ",filetypes=[("JSON","*.json")])
        if not a:return
        b=filedialog.askopenfilename(parent=win,title="Catalog mới",filetypes=[("JSON","*.json")])
        if not b:return
        result=compare_catalogs(load_catalog(a),load_catalog(b));page=0;render()
    def move(n):
        nonlocal page
        if result is not None:page+=n;render()
    bar=ttk.Frame(progress);bar.pack(fill="x")
    ttk.Button(bar,text="Làm mới",command=lambda:app.guard(refresh)).pack(side="left")
    ttk.Button(bar,text="Lưu snapshot có hash",command=lambda:app.guard(snapshot)).pack(side="left",padx=4)
    bar=ttk.Frame(diff);bar.pack(fill="x")
    for label,fn in (("So sánh 2 JSON",compare),("Trang trước",lambda:move(-1)),("Trang sau",lambda:move(1)),("Xuất diff",lambda:save(result,"asset-diff.json") if result is not None else None)):
        ttk.Button(bar,text=label,command=lambda fn=fn:app.guard(fn)).pack(side="left",padx=4)
    refresh()
