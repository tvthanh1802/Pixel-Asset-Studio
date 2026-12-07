"""Paginated acceptance dashboard."""
import json
import tkinter as tk
from tkinter import ttk, filedialog
from acceptance_v10000 import acceptance_report

def acceptance_window(app):
    game=app.choose_game()
    if not game:return
    reg=app.registry
    win=tk.Toplevel(app.root);win.title("Asset Acceptance V10000");win.geometry("1080x650");win.transient(app.root);win.grab_set()
    frame=ttk.Frame(win,padding=16);frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Asset Acceptance · V10000",style="Title.TLabel").pack(anchor="w")
    ttk.Label(frame,text="Đối chiếu SHA-256 của PNG, JSON, TRES đã duyệt với file game; không thay đổi dữ liệu.").pack(anchor="w")
    summary=tk.StringVar();ttk.Label(frame,textvariable=summary,wraplength=980).pack(anchor="w",pady=10)
    bar=ttk.Frame(frame);bar.pack(fill="x")
    filter_=tk.StringVar(value="Chỉ lỗi");query=tk.StringVar();page=0;report=None
    combo=ttk.Combobox(bar,textvariable=filter_,values=("Chỉ lỗi","Tất cả","match","missing","conflict","unsafe","source_error","unfinished","reference_missing","reference_unsafe"),state="readonly",width=22);combo.pack(side="left")
    ttk.Entry(bar,textvariable=query,width=40).pack(side="left",padx=8)
    f=ttk.Frame(frame);f.pack(fill="both",expand=True,pady=10)
    tree=ttk.Treeview(f,columns=("state","sheet","path","detail"),show="headings")
    for k,label,w in (("state","Trạng thái",145),("sheet","Sheet",155),("path","Đường dẫn",400),("detail","Chi tiết",300)):
        tree.heading(k,text=label);tree.column(k,width=w)
    scroll=ttk.Scrollbar(f,command=tree.yview);tree.configure(yscrollcommand=scroll.set);scroll.pack(side="right",fill="y");tree.pack(fill="both",expand=True)
    footer=ttk.Frame(frame);footer.pack(fill="x");indicator=tk.StringVar();ttk.Label(footer,textvariable=indicator).pack(side="left")
    def render(reset=False):
        nonlocal page
        if reset:page=0
        mode=filter_.get();q=query.get().casefold()
        rows=[r for r in report["records"] if (mode=="Tất cả" or (mode=="Chỉ lỗi" and r["state"]!="match") or mode==r["state"]) and q in " ".join(str(r[k] or "") for k in ("state","sheet","path","detail")).casefold()]
        pages=max(1,(len(rows)+99)//100);page=max(0,min(page,pages-1))
        tree.delete(*tree.get_children())
        for r in rows[page*100:page*100+100]:tree.insert("","end",values=(r["state"],r["sheet"] or "",r["path"],r["detail"]))
        indicator.set(f"Trang {page+1}/{pages} · {len(rows)} dòng (có thể có nhiều lỗi trên cùng tài nguyên)")
    def scan():
        nonlocal report
        if reg is not app.registry:raise ValueError("Dự án đã thay đổi")
        report=acceptance_report(reg,game)
        summary.set(("Đạt kiểm tra tĩnh" if report["static_pass"] else "Chưa đạt kiểm tra tĩnh")+" · Chưa kiểm thử runtime Godot · "+", ".join(f"{k}: {v}" for k,v in sorted(report["counts"].items()))+f" · Bỏ qua {report['skipped']} file")
        render(True)
    def move(n):
        nonlocal page
        page+=n;render()
    def save():
        dest=filedialog.asksaveasfilename(parent=win,defaultextension=".json",filetypes=[("JSON","*.json")])
        if dest:
            with open(dest,"x",encoding="utf-8") as out:json.dump(report,out,ensure_ascii=False,indent=2)
    for label,fn in (("Lọc",lambda:render(True)),("Quét lại",scan),("Xuất JSON",save)):ttk.Button(bar,text=label,command=lambda fn=fn:app.guard(fn)).pack(side="left",padx=4)
    for label,n in (("Trước",-1),("Sau",1)):ttk.Button(footer,text=label,command=lambda n=n:move(n)).pack(side="right",padx=4)
    combo.bind("<<ComboboxSelected>>",lambda e:render(True))
    scan()
