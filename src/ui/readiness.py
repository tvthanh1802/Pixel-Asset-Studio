import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from src.quality.readiness import readiness,export_selected
from src.core.catalog import save_json
from src.ui.atlas import atlas_import_window
from src.ui.importer import import_window

def readiness_window(app):
    project=app.choose_game()
    if not project:return
    reg=app.registry
    win=tk.Toplevel(app.root);win.title("Production Hub V1000");win.geometry("1080x720");win.transient(app.root)
    body=ttk.Frame(win,padding=16);body.pack(fill="both",expand=True)
    ttk.Label(body,text="Production Hub",style="Title.TLabel").pack(anchor="w")
    ttk.Label(body,text=project,wraplength=1000).pack(anchor="w")
    summary=tk.StringVar();ttk.Label(body,textvariable=summary,wraplength=1000).pack(anchor="w",pady=8)
    bar=ttk.Frame(body);bar.pack(fill="x")
    query=tk.StringVar();ttk.Entry(bar,textvariable=query,width=28).pack(side="left")
    action=tk.StringVar(value="all");ttk.Combobox(bar,textvariable=action,state="readonly",values=("all","generate","review","export","installed","blocked"),width=14).pack(side="left",padx=6)
    table=ttk.Frame(body);table.pack(fill="both",expand=True,pady=8)
    tree=ttk.Treeview(table,columns=("id","pack","cells","status","action","missing","issues"),show="headings")
    for k,label,w in (("id","Sheet",240),("pack","Pack",125),("cells","Ô",55),("status","Trạng thái",105),("action","Bước tiếp",105),("missing","Thiếu file",80),("issues","Lỗi",55)):
        tree.heading(k,text=label);tree.column(k,width=w)
    sb=ttk.Scrollbar(table,command=tree.yview);tree.configure(yscrollcommand=sb.set);sb.pack(side="right",fill="y");tree.pack(fill="both",expand=True)
    note=tk.StringVar();ttk.Label(body,textvariable=note,wraplength=1000).pack(anchor="w")
    report={}
    def ensure():
        if reg is not app.registry:raise ValueError("Dự án đã thay đổi; mở lại Hub")
    def render(*_):
        tree.delete(*tree.get_children())
        for row in report.get("sheets",[]):
            if action.get()!="all" and action.get()!=row["action"]:continue
            if query.get().casefold() not in (row["id"]+" "+row["pack"]).casefold():continue
            tree.insert("","end",iid=row["id"],values=tuple(row[k] for k in ("id","pack","cells","status","action","missing"))+(len(row["issues"]),))
    def refresh():
        ensure();report.clear();report.update(readiness(reg,project))
        summary.set(f"{report['progress']['total']} asset · "+ " · ".join(f"{k}: {v}" for k,v in report["actions"].items())+" · Kiểm tra tĩnh: "+("ĐẠT" if report["acceptance"]["static_pass"] else "CHƯA ĐẠT"))
        note.set(f"Lỗi toàn dự án: {report['acceptance']['counts']} · file bỏ qua: {report['acceptance']['skipped']}")
        render()
    def details(*_):
        ids=tree.selection()
        if not ids:return
        row=next(r for r in report["sheets"] if r["id"]==ids[0])
        note.set(row["id"]+": "+("; ".join(x["state"]+" "+x["path"]+" "+x["detail"] for x in row["issues"][:5]) or row["action"]))
    def export():
        ensure();ids=tree.selection()
        if ids and messagebox.askyesno("Xuất Godot",f"Kiểm tra lại và xuất {len(ids)} sheet đã chọn? Không ghi đè file khác nội dung.",parent=win):
            try:export_selected(reg,project,ids)
            finally:app.refresh();refresh()
    def save():
        ensure()
        p=filedialog.asksaveasfilename(parent=win,defaultextension=".json",initialfile="production-readiness.json")
        if p:save_json(readiness(reg,project),p)
    def launch(fn):
        ensure();fn(app)
    query.trace_add("write",render);action.trace_add("write",render);tree.bind("<<TreeviewSelect>>",details)
    for label,fn in (("Làm mới",refresh),("Nhập atlas",lambda:launch(atlas_import_window)),("Nhập PNG",lambda:launch(import_window)),("Xuất báo cáo",save),("Xuất đã chọn",export)):
        ttk.Button(bar,text=label,command=lambda fn=fn:app.guard(fn)).pack(side="left",padx=3)
    refresh()
