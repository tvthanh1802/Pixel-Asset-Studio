import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import json
from prompt_v1100 import prompt_report

def prompt_window(app,sid):
    _,spec=app.registry.get(sid)
    win=tk.Toplevel(app.root);win.title("Pixel Art Prompt Lab V1100");win.geometry("900x680");win.transient(app.root);win.grab_set()
    ttk.Label(win,text="Pixel Art Prompt Lab",style="Title.TLabel").pack(anchor="w",padx=16,pady=12)
    provider=tk.StringVar(value=app.provider.get())
    ttk.Combobox(win,textvariable=provider,values=["Muse","ComfyUI"],state="readonly").pack(anchor="w",padx=16)
    note=tk.StringVar();ttk.Label(win,textvariable=note,wraplength=850).pack(anchor="w",padx=16,pady=8)
    body=tk.Text(win,wrap="word");body.pack(fill="both",expand=True,padx=16,pady=8)
    def report():return prompt_report(spec,provider.get())
    def refresh(*_):
        r=report();note.set(f"{r['cells']} cells · SHA256 {r['sha256'][:12]} · "+"; ".join(r["warnings"]))
        body.configure(state="normal");body.delete("1.0","end");body.insert("1.0",r["prompt"]);body.configure(state="disabled")
    def copy():app.root.clipboard_clear();app.root.clipboard_append(report()["prompt"])
    def save():
        p=filedialog.asksaveasfilename(parent=win,defaultextension=".json")
        if p:
            try:
                with open(p,"x",encoding="utf-8") as f:json.dump(report(),f,ensure_ascii=False,indent=2)
            except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    bar=ttk.Frame(win);bar.pack(pady=8)
    ttk.Button(bar,text="Copy prompt",command=copy).pack(side="left",padx=4);ttk.Button(bar,text="Xuất báo cáo JSON",command=save).pack(side="left",padx=4)
    provider.trace_add("write",refresh);refresh()
