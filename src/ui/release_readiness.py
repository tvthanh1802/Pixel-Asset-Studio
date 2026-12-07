import tkinter as tk
from tkinter import ttk,messagebox,filedialog,simpledialog
from src.release.bundle import catalog
from src.release.updates import CHECKS
from src.release.readiness import readiness_report,prepare_release,write_report

def production_center(app):
    win=tk.Toplevel(app.root);win.title("Production Gate");win.geometry("1050x740");win.transient(app.root);win.grab_set()
    ttk.Label(win,text="Production Gate",style="Title.TLabel").pack(anchor="w",padx=16,pady=12)
    bar=ttk.Frame(win,padding=8);bar.pack(fill="x")
    packs=sorted({r["pack"] for r in catalog(app.registry)})
    combo=ttk.Combobox(bar,values=["Tất cả",*[p or "(Không pack)" for p in packs]],state="readonly");combo.current(0);combo.pack(side="left")
    project=None
    info=tk.StringVar(value="Chưa kiểm tra");ttk.Label(win,textvariable=info,wraplength=980).pack(anchor="w",padx=16)
    checks={}
    panel=ttk.LabelFrame(win,text="Nghiệm thu thực tế (tự xác nhận)",padding=8);panel.pack(fill="x",padx=16,pady=8)
    for i,k in enumerate(CHECKS):
        v=tk.StringVar(value="not_run");checks[k]=v;ttk.Label(panel,text=k).grid(row=i//3*2,column=i%3,padx=8,sticky="w")
        ttk.Combobox(panel,textvariable=v,values=["not_run","pass","fail"],state="readonly",width=17).grid(row=i//3*2+1,column=i%3,padx=8,sticky="w")
    tree=ttk.Treeview(win,columns=("status","issues"),show="tree headings");tree.heading("#0",text="Atlas");tree.heading("status",text="Trạng thái");tree.heading("issues",text="Vấn đề");tree.column("#0",width=350);tree.column("status",width=100);tree.column("issues",width=500);tree.pack(fill="both",expand=True,padx=16,pady=8)
    def pack():return None if combo.current()==0 else packs[combo.current()-1]
    def report():return readiness_report(app.registry,pack(),project,{k:v.get() for k,v in checks.items()})
    def run(fn):
        try:fn()
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    def refresh():
        r=report();tree.delete(*tree.get_children())
        health={x["id"]:x for x in r["workspace"]["sheets"]}
        for x in r["quality"]["sheets"]:
            h=health[x["id"]];tree.insert("","end",text=x["id"],values=(x["status"],"; ".join(x["errors"]+h["errors"]+h["warnings"])))
        for x in r["workspace"]["sheets"]:
            if x["id"] not in {y["id"] for y in r["quality"]["sheets"]} and x["errors"]:tree.insert("","end",text=x["id"],values=(x["status"],"; ".join(x["errors"])))
        for key in ("orphan_review_entries","orphan_jobs"):
            for item in r["workspace"][key]:tree.insert("","end",text=item,values=("CHECK",key))
        info.set(f"Local: {'PASS' if r['local_pass'] else 'BLOCKED'} · nghiệm thu: {'đã xác nhận' if r['release_ready'] else 'chưa đủ'} · Godot: {project or 'chưa chọn'} · cảnh báo: {len(r['warnings'])}")
    def select():
        nonlocal project
        p=app.choose_game()
        if p:project=p;refresh()
    def save():
        p=filedialog.asksaveasfilename(parent=win,defaultextension=".json")
        if p:write_report(report(),p)
    def bundle():
        v=simpledialog.askstring("RC","Phiên bản asset",initialvalue="1.0-rc",parent=win)
        if not v:return
        p=filedialog.asksaveasfilename(parent=win,defaultextension=".zip")
        if p:
            prepare_release(app.registry,p,v,pack(),project);messagebox.showinfo("RC","Đã tạo ZIP qua kiểm tra local. Không thay thế nghiệm thu.",parent=win)
    for label,fn in [("Chọn Godot",select),("Kiểm tra",refresh),("Xuất báo cáo",save),("Tạo ZIP RC",bundle)]:ttk.Button(bar,text=label,command=lambda fn=fn:run(fn)).pack(side="left",padx=4)
    combo.bind("<<ComboboxSelected>>",lambda _:run(refresh));run(refresh)
