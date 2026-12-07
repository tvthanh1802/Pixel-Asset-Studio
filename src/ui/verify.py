import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import json
from src.release.verify import verify_release
from src.release.readiness import write_report

def verify_window(app):
    win=tk.Toplevel(app.root);win.title("Independent Release Verifier");win.geometry("1000x680");win.transient(app.root);win.grab_set()
    ttk.Label(win,text="Release Verifier",style="Title.TLabel").pack(anchor="w",padx=16,pady=12)
    note=tk.StringVar(value="Chọn ZIP đã phát hành. Không sửa game hoặc giải nén ZIP.");ttk.Label(win,textvariable=note,wraplength=930).pack(anchor="w",padx=16)
    out=tk.Text(win,wrap="word");out.pack(fill="both",expand=True,padx=16,pady=8)
    state={}
    def run(project=False):
        source=filedialog.askopenfilename(parent=win,filetypes=[("Release ZIP","*.zip")])
        if not source:return
        target=app.choose_game() if project else None
        if project and not target:return
        state.clear();out.delete("1.0","end")
        try:
            r=verify_release(source,target);state.update(r);note.set(f"Checksum PASS · Metadata {'PASS' if r['metadata_pass'] else 'FAIL'} · {r['png_count']} PNG · Godot: "+("khớp" if r["installed_match"] else "chưa khớp" if target else "chưa kiểm tra"));out.insert("1.0",json.dumps(r,ensure_ascii=False,indent=2))
        except Exception as e:note.set("FAIL: "+str(e))
    def save():
        if not state:return
        p=filedialog.asksaveasfilename(parent=win,defaultextension=".json")
        if p:
            try:write_report(state,p)
            except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    bar=ttk.Frame(win);bar.pack(pady=8)
    for label,fn in [("Kiểm tra ZIP",run),("Đối chiếu Godot",lambda:run(True)),("Xuất báo cáo",save)]:ttk.Button(bar,text=label,command=fn).pack(side="left",padx=4)
