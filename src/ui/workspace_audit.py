import tkinter as tk
from tkinter import ttk,messagebox,filedialog
import json
from src.quality.workspace_audit import audit_workspace

def audit_window(app):
    win=tk.Toplevel(app.root);win.title("Workspace Health");win.geometry("1080x680");win.transient(app.root);win.grab_set()
    ttk.Label(win,text="Workspace Health & Asset Provenance",style="Title.TLabel").pack(anchor="w",padx=16,pady=12)
    note=tk.StringVar();ttk.Label(win,textvariable=note,wraplength=1000).pack(anchor="w",padx=16)
    panel=ttk.Frame(win);panel.pack(fill="both",expand=True,padx=16,pady=10)
    tree=ttk.Treeview(panel,columns=("status","files","issues"),show="tree headings")
    tree.heading("#0",text="Atlas");tree.column("#0",width=300)
    for k,w in (("status",100),("files",70),("issues",480)):tree.heading(k,text=k);tree.column(k,width=w)
    scroll=ttk.Scrollbar(panel,command=tree.yview);tree.configure(yscrollcommand=scroll.set);scroll.pack(side="right",fill="y");tree.pack(fill="both",expand=True)
    only=tk.BooleanVar(value=True);state={}
    def render():
        tree.delete(*tree.get_children())
        for r in state.get("sheets",[]):
            if only.get() and not (r["errors"] or r["warnings"]):continue
            tree.insert("","end",text=r["id"],values=(r["status"],len(r["files"]),"; ".join(r["errors"]+r["warnings"])))
    def refresh():
        try:
            r=audit_workspace(app.registry);state.clear();state.update(r)
            note.set(f"{'PASS' if r['passed'] else 'CHECK'} · {len(r['sheets'])} atlas · {len(r['orphan_review_entries'])} mục review không liên kết · {len(r['orphan_jobs'])} job không liên kết")
            render()
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    def save():
        if not state:return
        p=filedialog.asksaveasfilename(parent=win,defaultextension=".json")
        if p:
            try:
                with open(p,"x",encoding="utf-8") as f:json.dump(state,f,ensure_ascii=False,indent=2)
            except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    bar=ttk.Frame(win,padding=10);bar.pack(fill="x")
    ttk.Checkbutton(bar,text="Chỉ hiện cảnh báo / lỗi",variable=only,command=render).pack(side="left")
    ttk.Button(bar,text="Kiểm tra lại",command=refresh).pack(side="left",padx=8)
    ttk.Button(bar,text="Xuất báo cáo JSON",command=save).pack(side="left")
    refresh()
