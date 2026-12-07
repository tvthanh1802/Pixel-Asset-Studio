import json
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
from pathlib import Path
from src.quality.sheet_quality import inspect_sheet, retry_plan

def quality_window(app):
    reg = app.registry
    win = tk.Toplevel(app.root)
    win.title("Asset QA V6000"); win.geometry("910x650"); win.transient(app.root); win.grab_set()
    body = ttk.Frame(win,padding=14); body.pack(fill="both",expand=True)
    ttk.Label(body,text="Kiểm tra kỹ thuật · Không thay thế đánh giá hình ảnh bằng mắt").pack(anchor="w")
    ids = [r["id"] for r in reg.rows() if r["status"] != "pending"]
    selection = tk.StringVar(value=ids[0] if ids else "")
    combo=ttk.Combobox(body,textvariable=selection,values=ids,state="readonly");combo.pack(fill="x",pady=8)
    output=tk.Text(body,wrap="word",state="disabled");output.pack(fill="both",expand=True)
    state={}
    def inspect():
        report=inspect_sheet(reg,selection.get());state["report"]=report
        out=[f"{report['sheet']} · {report['counts']}"]
        if report["source_warning"]:out.append(report["source_warning"])
        for c in report["cells"]:
            out.append(f"{c['index']}: {c['path']} · {c['state']} · visible={c['coverage']}")
            out.extend(c["errors"]+c["warnings"])
        output.configure(state="normal");output.delete("1.0","end");output.insert("1.0","\n".join(out));output.configure(state="disabled")
    def save():
        inspect()
        path=filedialog.asksaveasfilename(parent=win,defaultextension=".json")
        if path:
            with Path(path).open("x",encoding="utf-8") as f:json.dump(state["report"],f,ensure_ascii=False,indent=2)
    def revise():
        text=simpledialog.askstring("Prompt sửa lỗi","Nêu lỗi cần sửa (tối đa 1000 ký tự). Tạo job mới, giữ nguyên ảnh cũ.",parent=win)
        if text:
            sid=retry_plan(reg,selection.get(),text)
            app.refresh()
            messagebox.showinfo("Đã tạo revision",sid+" · pending, chưa gửi Muse",parent=win)
    def guard(fn):
        try:fn()
        except Exception as exc:messagebox.showerror("Asset QA",str(exc),parent=win)
    combo.bind("<<ComboboxSelected>>",lambda _:guard(inspect))
    bar=ttk.Frame(body);bar.pack(fill="x",pady=8)
    for label,fn in (("Kiểm tra",inspect),("Xuất báo cáo",save),("Tạo lại có chỉnh prompt",revise)):
        ttk.Button(bar,text=label,command=lambda fn=fn:guard(fn)).pack(side="left",padx=4)
    if ids:guard(inspect)
