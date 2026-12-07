import tkinter as tk
from tkinter import ttk,filedialog,messagebox,simpledialog
import json
from production_v20 import gate,release_bundle,verify_bundle,write_catalog,catalog

def release_window(app):
    win=tk.Toplevel(app.root);win.title("Production Release · V20");win.geometry("1040x680");win.transient(app.root);win.grab_set()
    ttk.Label(win,text="Production Release",style="Title.TLabel").pack(anchor="w",padx=16,pady=12)
    bar=ttk.Frame(win);bar.pack(fill="x",padx=16)
    packs=sorted({r["pack"] for r in catalog(app.registry)})
    options=["Tất cả",*[(p or "(Không pack)") for p in packs]]
    choice=ttk.Combobox(bar,values=options,state="readonly");choice.current(0);choice.pack(side="left")
    project=None
    info=tk.StringVar();ttk.Label(win,textvariable=info).pack(anchor="w",padx=16,pady=8)
    panel=ttk.Frame(win);panel.pack(fill="both",expand=True,padx=16)
    tree=ttk.Treeview(panel,columns=("state","cells","errors"),show="tree headings")
    tree.heading("#0",text="Sheet");tree.column("#0",width=300)
    for k,w in (("state",90),("cells",70),("errors",440)):tree.heading(k,text=k);tree.column(k,width=w)
    scroll=ttk.Scrollbar(panel,command=tree.yview);tree.configure(yscrollcommand=scroll.set);scroll.pack(side="right",fill="y");tree.pack(fill="both",expand=True)
    def pack():return None if choice.current()==0 else packs[choice.current()-1]
    def report():return gate(app.registry,pack(),project)
    def refresh(*_):
        tree.delete(*tree.get_children())
        try:
            r=report()
            for x in r["sheets"]:tree.insert("","end",text=x["id"],values=(x["status"],x["cells"],"; ".join(x["errors"])))
            info.set(f"{'PASS' if r['passed'] else 'BLOCKED'} · {len(r['sheets'])} sheet · Godot path: {project or 'chưa kiểm tra'}")
        except Exception as e:info.set(str(e))
    def select_project():
        nonlocal project
        p=app.choose_game()
        if p:project=p;refresh()
    def bundle():
        try:
            v=simpledialog.askstring("Release","Tên phiên bản asset",initialvalue="1.0.0",parent=win)
            if not v:return
            p=filedialog.asksaveasfilename(parent=win,defaultextension=".zip")
            if p:
                m=release_bundle(app.registry,p,v,pack(),project);messagebox.showinfo("Release",f"Đã kiểm tra {len(m['files'])} file",parent=win)
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    def verify():
        p=filedialog.askopenfilename(parent=win,filetypes=[("ZIP","*.zip")])
        if p:
            try:m=verify_bundle(p);messagebox.showinfo("Checksum",f"PASS · {m['release']} · {len(m['files'])} file",parent=win)
            except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    def save(as_csv=False):
        p=filedialog.asksaveasfilename(parent=win,defaultextension=".csv" if as_csv else ".json")
        if p:
            try:
                if as_csv:write_catalog(app.registry,p,pack=pack())
                else:
                    with open(p,"x",encoding="utf-8") as f:json.dump(report(),f,ensure_ascii=False,indent=2)
            except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    for label,cmd in [("Kiểm tra",refresh),("Chọn Godot",select_project),("Báo cáo JSON",save),("Catalog CSV",lambda:save(True)),("Tạo ZIP release",bundle),("Kiểm tra ZIP",verify)]:ttk.Button(bar,text=label,command=cmd).pack(side="left",padx=3)
    choice.bind("<<ComboboxSelected>>",refresh);refresh()
