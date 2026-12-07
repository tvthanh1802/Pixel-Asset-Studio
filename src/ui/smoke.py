import json
import tkinter as tk
from tkinter import ttk,filedialog
from src.quality.smoke import run_smoke

def smoke_window(app):
    win=tk.Toplevel(app.root);win.title("Production Self-test");win.geometry("780x530");win.transient(app.root);win.grab_set()
    frame=ttk.Frame(win,padding=16);frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Production Self-test",style="Title.TLabel").pack(anchor="w")
    ttk.Label(frame,text="Dùng ảnh mẫu và thư mục tạm. Không gọi AI, không sửa dự án đang mở.",wraplength=720).pack(anchor="w",pady=8)
    box=tk.Text(frame,wrap="word",state="disabled");box.pack(fill="both",expand=True)
    result=None
    def run():
        nonlocal result
        result=run_smoke()
        box.configure(state="normal");box.delete("1.0","end");box.insert("1.0",json.dumps(result,ensure_ascii=False,indent=2));box.configure(state="disabled")
    def save():
        if result is None:return
        p=filedialog.asksaveasfilename(parent=win,defaultextension=".json",filetypes=[("JSON","*.json")])
        if p:
            with open(p,"x",encoding="utf-8") as f:json.dump(result,f,ensure_ascii=False,indent=2)
    bar=ttk.Frame(frame);bar.pack(fill="x",pady=8)
    ttk.Button(bar,text="Chạy tự kiểm tra",command=lambda:app.guard(run),style="Primary.TButton").pack(side="left")
    ttk.Button(bar,text="Xuất JSON",command=lambda:app.guard(save)).pack(side="left",padx=6)
