import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from pathlib import Path
import json
from src.factory.design_director import TEMPLATE,compile_design,audit,apply_plan

def director_window(app):
    win=tk.Toplevel(app.root);win.title("Asset Director");win.geometry("1100x760");win.transient(app.root);win.grab_set()
    ttk.Label(win,text="Asset Director",style="Title.TLabel").pack(anchor="w",padx=16,pady=8)
    ttk.Label(win,text="ASSET | P0/P1/P2 | pack | type | subject | style · name:detail cho animation/portrait").pack(anchor="w",padx=16)
    text=tk.Text(win,height=12,wrap="word");text.pack(fill="x",padx=16,pady=8);text.insert("1.0",TEMPLATE)
    bar=ttk.Frame(win);bar.pack(fill="x",padx=16)
    stats=tk.StringVar(value="Xem trước trước khi nhập.");ttk.Label(win,textvariable=stats).pack(anchor="w",padx=16,pady=6)
    tree=ttk.Treeview(win,columns=("priority","kind","cells","state"),show="tree headings",selectmode="extended")
    tree.heading("#0",text="Sheet ID");tree.column("#0",width=420)
    for k,label in (("priority","Ưu tiên"),("kind","Loại"),("cells","Số ô"),("state","Trạng thái")):
        tree.heading(k,text=label);tree.column(k,width=110)
    tree.pack(fill="both",expand=True,padx=16,pady=8)
    def load():
        p=filedialog.askopenfilename(parent=win,filetypes=[("Design","*.md *.txt"),("All","*.*")])
        if p:
            try:text.delete("1.0","end");text.insert("1.0",Path(p).read_text(encoding="utf-8-sig"));preview()
            except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    def entries():return compile_design(text.get("1.0","end"),app.registry.root)
    def preview():
        tree.delete(*tree.get_children())
        try:
            rows=audit(app.registry,entries())
            for r in rows:
                s=r["spec"];tree.insert("","end",text=s["id"],values=(r["priority"],s.get("category","sprite"),len(s["cells"]),r["state"]))
            stats.set(f"{len(rows)} atlas · {sum(len(r['spec']['cells']) for r in rows)} ô · {sum(r['state']=='conflict' for r in rows)} xung đột")
        except Exception as e:stats.set(str(e))
    def apply(run=False):
        try:
            rows=entries()
            if not messagebox.askyesno("Xác nhận","Nhập kế hoạch mới? Không ghi đè kết quả đã có.",parent=win):return
            ids=apply_plan(app.registry,rows);app.refresh();preview()
            if run:
                win.destroy();app.guard(lambda:app.start(ids))
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    def export():
        try:
            rows=entries();p=filedialog.asksaveasfilename(parent=win,defaultextension=".json")
            if p:
                with open(p,"x",encoding="utf-8") as f:json.dump([r["spec"] for r in rows],f,ensure_ascii=False,indent=2)
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    for label,cmd in [("Mở thiết kế",load),("Xem trước",preview),("Xuất JSON kế hoạch",export),("Nhập kế hoạch",apply),("Nhập & chạy hàng đợi",lambda:apply(True))]:
        ttk.Button(bar,text=label,command=cmd).pack(side="left",padx=4)
    preview()
