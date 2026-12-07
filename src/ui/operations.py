import tkinter as tk
from tkinter import ttk
from src.core.operations import Queue
from src.ui.theme import STATES

def dashboard_window(app):
    win=tk.Toplevel(app.root);win.title("Production Dashboard");win.geometry("1050x650");win.transient(app.root);win.grab_set()
    stats=app.registry.stats();total=sum(v[1] for v in stats.values());done=sum(stats.get(k,(0,0))[1] for k in ("review","approved","exported"))
    ttk.Label(win,text=f"Tiến độ: {done:,} / {total:,} asset đã tạo",style="Title.TLabel").pack(pady=12)
    ttk.Progressbar(win,maximum=max(1,total),value=done,length=650).pack(pady=8)
    ttk.Label(win,text=" · ".join(f"{STATES[k]}: {v[1]:,}" for k,v in stats.items())).pack()
    q=Queue(app.registry)
    batches=q.db.execute("SELECT * FROM batches ORDER BY rowid DESC LIMIT 100").fetchall()
    choice=ttk.Combobox(win,values=[f"{b['created']} · {b['provider']} · {b['id'][:8]}" for b in batches],state="readonly");choice.pack(fill="x",padx=16,pady=12)
    panel=ttk.Frame(win);panel.pack(fill="both",expand=True,padx=16,pady=8)
    tree=ttk.Treeview(panel,columns=("state","attempts","error","updated"),show="tree headings")
    tree.heading("#0",text="Sheet");tree.column("#0",width=210)
    for k,label,width in (("state","Trạng thái",90),("attempts","Lần thử",70),("error","Lỗi",380),("updated","Cập nhật",180)):
        tree.heading(k,text=label);tree.column(k,width=width)
    scroll=ttk.Scrollbar(panel,command=tree.yview);tree.configure(yscrollcommand=scroll.set);scroll.pack(side="right",fill="y");tree.pack(fill="both",expand=True)
    def refresh(*_):
        tree.delete(*tree.get_children())
        if choice.current()<0:return
        for r in q.jobs(batches[choice.current()]["id"]):tree.insert("","end",text=r["sheet"],values=(r["state"],r["attempts"],r["error"] or "",r["updated"]))
    choice.bind("<<ComboboxSelected>>",refresh)
    if batches:choice.current(0);refresh()
