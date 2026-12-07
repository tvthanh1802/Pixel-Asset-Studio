import json
import tkinter as tk
from tkinter import ttk,filedialog
from src.quality.diagnostics import diagnostics

def diagnostics_window(app):
    win=tk.Toplevel(app.root);win.title("Production Diagnostics");win.geometry("850x620");win.transient(app.root);win.grab_set()
    frame=ttk.Frame(win,padding=16);frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Production Diagnostics",style="Title.TLabel").pack(anchor="w")
    ttk.Label(frame,text="Kiểm tra SQLite, dung lượng, cấu hình và lịch sử hàng đợi. Không gửi prompt hoặc khóa API.").pack(anchor="w",pady=8)
    box=tk.Text(frame,wrap="word");box.pack(fill="both",expand=True)
    report={}
    def refresh(network=False):
        nonlocal report
        report=diagnostics(app.registry,app.provider.get(),app.workflow,app.reference,network)
        box.configure(state="normal");box.delete("1.0","end");box.insert("1.0",json.dumps(report,ensure_ascii=False,indent=2));box.configure(state="disabled")
    def save():
        p=filedialog.asksaveasfilename(parent=win,defaultextension=".json",filetypes=[("JSON","*.json")])
        if p:
            with open(p,"x",encoding="utf-8") as f:json.dump(report,f,ensure_ascii=False,indent=2)
    bar=ttk.Frame(frame);bar.pack(fill="x",pady=8)
    for label,fn in (("Làm mới",refresh),("Test cổng local",lambda:refresh(True)),("Xuất báo cáo",save)):
        ttk.Button(bar,text=label,command=lambda fn=fn:app.guard(fn)).pack(side="left",padx=4)
    refresh()
