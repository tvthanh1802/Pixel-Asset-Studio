"""Godot integration dashboard."""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
from pathlib import Path
from integration_v2000 import audit, build_missing_plan

LABELS = {"none":"Đã có file","manual":"Kiểm tra thủ công","plan":"Thêm kế hoạch",
          "create_existing":"Chờ tạo","review_existing":"Chờ duyệt","export_existing":"Xuất sheet đã duyệt"}

def integration_window(app):
    project = app.choose_game()
    if not project:
        return
    reg = app.registry
    win = tk.Toplevel(app.root)
    win.title("Godot Integration V2000")
    win.geometry("1100x650")
    frame = ttk.Frame(win,padding=16); frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Godot · Kiểm tra tài nguyên thiếu",font=("Segoe UI",18,"bold")).pack(anchor="w")
    ttk.Label(frame,text=str(project)).pack(anchor="w")
    summary = tk.StringVar()
    ttk.Label(frame,textvariable=summary,wraplength=1000).pack(anchor="w",pady=8)
    ttk.Label(frame,text="Quét đường dẫn res:// tĩnh; không sửa game, không suy ra kích thước hoặc thiết kế từ tên file.").pack(anchor="w")
    toolbar = ttk.Frame(frame); toolbar.pack(fill="x",pady=8)
    missing = tk.BooleanVar(value=True)
    width=tk.IntVar(value=32); height=tk.IntVar(value=32)
    tableframe=ttk.Frame(frame); tableframe.pack(fill="both",expand=True)
    table=ttk.Treeview(tableframe,columns=("path","action","sheet","users"),show="headings",selectmode="extended")
    for c,label,w in (("path","Đường dẫn",390),("action","Xử lý",160),("sheet","Sheet",150),("users","Tham chiếu từ",330)):
        table.heading(c,text=label); table.column(c,width=w)
    scroll=ttk.Scrollbar(tableframe,command=table.yview); table.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right",fill="y"); table.pack(fill="both",expand=True)
    data={}
    def refresh():
        nonlocal data
        data=audit(reg,project)
        table.delete(*table.get_children())
        for i,r in enumerate(data["references"]):
            if missing.get() and r["status"]=="present": continue
            table.insert("","end",iid=str(i),values=(r["path"],LABELS[r["action"]],r["sheet"] or "—",", ".join(r["referenced_by"])))
        c=data["action_counts"]
        summary.set(f"Thiếu: {data['missing']} · Cần lập kế hoạch: {c['plan']} · Chờ tạo: {c['create_existing']} · Chờ duyệt: {c['review_existing']} · Cần xuất: {c['export_existing']} · Thủ công: {c['manual']} · File quét bỏ qua: {data['skipped']}")
    def plan():
        if app.registry is not reg: raise ValueError("Dự án Studio đã thay đổi; mở lại cửa sổ.")
        paths=[data["references"][int(i)]["path"] for i in table.selection()]
        specs=build_missing_plan(reg,project,paths,width.get(),height.get())
        if messagebox.askyesno("Xác nhận",f"Thêm {len(specs)} sheet {width.get()}×{height.get()} vào hàng đợi? Chỉ chọn nếu kích thước và nội dung phù hợp game. Không tự tạo ảnh hoặc ghi file game.",parent=win):
            reg.load_plan(specs);app.refresh();refresh()
    def save():
        p=filedialog.asksaveasfilename(parent=win,defaultextension=".json",filetypes=[("JSON","*.json")])
        if p:
            with Path(p).open("x",encoding="utf-8") as f: json.dump(audit(reg,project),f,ensure_ascii=False,indent=2)
    ttk.Checkbutton(toolbar,text="Ẩn file đã có",variable=missing,command=lambda:app.guard(refresh)).pack(side="left")
    ttk.Button(toolbar,text="Quét lại",command=lambda:app.guard(refresh)).pack(side="left",padx=8)
    ttk.Button(toolbar,text="Xuất JSON",command=lambda:app.guard(save)).pack(side="left")
    ttk.Label(toolbar,text="Kích thước W × H").pack(side="left",padx=(12,4))
    for var in (width,height): ttk.Spinbox(toolbar,from_=1,to=512,textvariable=var,width=5).pack(side="left",padx=2)
    ttk.Button(toolbar,text="Lập kế hoạch ô đã chọn",command=lambda:app.guard(plan)).pack(side="right")
    refresh()
