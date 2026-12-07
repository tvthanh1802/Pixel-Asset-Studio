import tkinter as tk
from tkinter import ttk,messagebox,filedialog
import json
from src.factory.batch_planner import production_plan
from src.core.asset_index import AssetIndex
from src.ui.theme import STATES

def factory_window(app):
    win=tk.Toplevel(app.root);win.title("AI Game Asset Factory");win.geometry("1040x680");win.transient(app.root);win.grab_set()
    ttk.Label(win,text="AI Game Asset Factory",style="Title.TLabel").pack(anchor="w",padx=16,pady=12)
    ttk.Label(win,text="Lập lượt sản xuất nhỏ, xem trước số yêu cầu; không tự gửi lại job đã thử.").pack(anchor="w",padx=16)
    bar=ttk.Frame(win,padding=10);bar.pack(fill="x")
    facets=AssetIndex(app.registry).facets();vals={}
    query=tk.StringVar();limit=tk.StringVar(value="10");order=tk.StringVar(value="registry")
    ttk.Entry(bar,textvariable=query,width=22).pack(side="left")
    for key,label in (("pack","Pack"),("category","Loại")):
        ttk.Label(bar,text=label).pack(side="left",padx=4)
        c=ttk.Combobox(bar,values=["Tất cả",*[v or "(Không pack)" for v in facets[key]]],state="readonly",width=14);c.current(0);c.pack(side="left");vals[key]=c
    ttk.Label(bar,text="Số sheet").pack(side="left",padx=4)
    ttk.Spinbox(bar,from_=1,to=100,textvariable=limit,width=5).pack(side="left")
    ttk.Combobox(bar,textvariable=order,values=["registry","small","large"],state="readonly",width=10).pack(side="left",padx=5)
    info=tk.StringVar();ttk.Label(win,textvariable=info,wraplength=950).pack(anchor="w",padx=16,pady=8)
    frame=ttk.Frame(win);frame.pack(fill="both",expand=True,padx=16)
    tree=ttk.Treeview(frame,columns=("pack","category","cells"),show="tree headings")
    tree.heading("#0",text="Sheet ID");tree.column("#0",width=420)
    for k,label in (("pack","Pack"),("category","Loại"),("cells","Số ô")):tree.heading(k,text=label);tree.column(k,width=120)
    scroll=ttk.Scrollbar(frame,command=tree.yview);tree.configure(yscrollcommand=scroll.set);scroll.pack(side="right",fill="y");tree.pack(fill="both",expand=True)
    state={}
    def plan():
        def selected(k):return None if vals[k].current()<=0 else facets[k][vals[k].current()-1]
        return production_plan(app.registry,query.get(),selected("pack"),selected("category"),int(limit.get()),order.get())
    def preview():
        state.clear();tree.delete(*tree.get_children())
        try:
            p=plan();state.update(p)
            for r in p["rows"]:tree.insert("","end",text=r["id"],values=(r["pack"],r["category"],r["cells"]))
            info.set(f"{p['matched']} atlas phù hợp · {p['eligible']} chưa thử · {p['deferred_attempted']} cần kiểm tra lịch sử · Lượt này: {p['requests']} yêu cầu / {p['cells']} ô")
        except Exception as e:info.set(str(e))
    def run():
        try:
            p=plan()
            if not p["ids"]:raise ValueError("Không có sheet mới phù hợp")
            if p!=state:preview();raise ValueError("Kế hoạch thay đổi; kiểm tra danh sách rồi bấm chạy lại")
            win.destroy();app.guard(lambda:app.start(p["ids"]))
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=app.root)
    def save():
        try:
            p=plan();dest=filedialog.asksaveasfilename(parent=win,defaultextension=".json")
            if dest:
                with open(dest,"x",encoding="utf-8") as f:json.dump(p,f,ensure_ascii=False,indent=2)
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    bottom=ttk.Frame(win,padding=10);bottom.pack(fill="x")
    for label,fn in [("Xem trước",preview),("Xuất kế hoạch JSON",save),("Chạy lượt đã xem",run)]:ttk.Button(bottom,text=label,command=fn).pack(side="left",padx=5)
    preview()
