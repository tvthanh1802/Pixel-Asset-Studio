"""Production dashboard for dependency-driven work."""
import json
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from production_v3000 import schedule

def production_window_v3000(app):
    project=app.choose_game()
    if not project:return
    reg=app.registry
    win=tk.Toplevel(app.root);win.title("Production Control V3000");win.geometry("1060x700");win.transient(app.root);win.grab_set()
    frame=ttk.Frame(win,padding=16);frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Production Control · V3000",style="Title.TLabel").pack(anchor="w")
    ttk.Label(frame,text="Ưu tiên sheet thiếu theo số file tham chiếu; nhóm theo thư mục nguồn, không tự suy đoán bản đồ.").pack(anchor="w")
    bar=ttk.Frame(frame);bar.pack(fill="x",pady=10)
    area=ttk.Combobox(bar,state="readonly",width=38);area.pack(side="left")
    limit=tk.StringVar(value="25");ttk.Label(bar,text="Số sheet tối đa").pack(side="left",padx=8)
    ttk.Spinbox(bar,from_=1,to=100,textvariable=limit,width=6).pack(side="left")
    summary=tk.StringVar();ttk.Label(frame,textvariable=summary,wraplength=950).pack(anchor="w",pady=8)
    def table(parent,cols):
        f=ttk.Frame(parent);f.pack(fill="both",expand=True)
        t=ttk.Treeview(f,columns=[c[0] for c in cols],show="headings",height=7)
        for key,label,w in cols:t.heading(key,text=label);t.column(key,width=w)
        s=ttk.Scrollbar(f,command=t.yview);t.configure(yscrollcommand=s.set);s.pack(side="right",fill="y");t.pack(fill="both",expand=True)
        return t
    areas=table(frame,[("area","Thư mục nguồn",420),("total","Tài nguyên",100),("present","Đã có",100),("missing","Thiếu",100)])
    ttk.Label(frame,text="Lượt sản xuất đề xuất",font=("Segoe UI",12,"bold")).pack(anchor="w",pady=8)
    batch=table(frame,[("id","Sheet",350),("sources","File tham chiếu",130),("missing","Asset thiếu",120),("cells","Số ô",120)])
    snapshot=None;folders=[]
    def current():
        if app.registry is not reg:raise ValueError("Dự án đã thay đổi")
        idx=area.current()
        return schedule(reg,project,folders[idx-1] if idx>0 else None,int(limit.get()))
    def refresh():
        nonlocal snapshot,folders
        p=current();snapshot=p
        folders=[x["area"] for x in p["areas"]];area.configure(values=["Toàn dự án",*folders]);area.current(folders.index(p["area"])+1 if p["area"] is not None else 0)
        areas.delete(*areas.get_children());batch.delete(*batch.get_children())
        for a in p["areas"]:areas.insert("","end",values=(a["area"],a["total"],a["present"],a["missing"]))
        for b in p["batch"]:batch.insert("","end",values=(b["id"],b["sources"],b["missing"],b["cells"]))
        t=p["totals"];a=t["actions"];summary.set(f"Đã có {t['present']}/{t['total']} · Thiếu {t['missing']} · Cần lập kế hoạch {a.get('plan',0)} · Chờ duyệt {a.get('review_existing',0)} · Cần xuất {a.get('export_existing',0)} · Thủ công {a.get('manual',0)} · Sheet mới {p['eligible']} · Đã có lịch sử hàng đợi {p['deferred']} · Bỏ qua {p['skipped']} file quét")
    def save():
        p=current();dest=filedialog.asksaveasfilename(parent=win,defaultextension=".json",filetypes=[("JSON","*.json")])
        if dest:
            with open(dest,"x",encoding="utf-8") as f:json.dump(p,f,ensure_ascii=False,indent=2)
    def run():
        p=current()
        if p!=snapshot:refresh();raise ValueError("Kế hoạch đã thay đổi; xem lại trước khi chạy")
        ids=[r["id"] for r in p["batch"]]
        if not ids:raise ValueError("Không có sheet mới phù hợp")
        win.destroy();app.start(ids)
    for label,fn in (("Quét / xem trước",refresh),("Xuất báo cáo JSON",save),("Chạy lượt đã xem",run)):
        ttk.Button(bar,text=label,command=lambda fn=fn:app.guard(fn)).pack(side="left",padx=4)
    area.bind("<<ComboboxSelected>>",lambda e:app.guard(refresh))
    refresh()
