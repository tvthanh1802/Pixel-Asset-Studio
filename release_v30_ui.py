import tkinter as tk
from tkinter import ttk,messagebox,filedialog
import json
from pathlib import Path
from production_v30 import compare_releases,inspect_update,stage_update,acceptance,CHECKS

def release_center(app):
    win=tk.Toplevel(app.root);win.title("V30 · Release Center");win.geometry("1050x700");win.transient(app.root);win.grab_set()
    ttk.Label(win,text="Release Center · V30",style="Title.TLabel").pack(anchor="w",padx=16,pady=12)
    ttk.Label(win,text="So sánh ZIP, kiểm tra Godot và chuẩn bị file mới bên ngoài game. Không ghi đè asset.").pack(anchor="w",padx=16)
    tabs=ttk.Notebook(win);tabs.pack(fill="both",expand=True,padx=16,pady=12)
    tab=ttk.Frame(tabs);tabs.add(tab,text="So sánh / cập nhật")
    bar=ttk.Frame(tab);bar.pack(fill="x",pady=8)
    output=tk.Text(tab,wrap="none");output.pack(fill="both",expand=True)
    state={}
    def zip_file():return filedialog.askopenfilename(parent=win,filetypes=[("Release ZIP","*.zip")])
    def show(report):
        state["report"]=report;output.delete("1.0","end");output.insert("1.0",json.dumps(report,ensure_ascii=False,indent=2))
    def run(fn):
        try:fn()
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    def compare():
        old=zip_file()
        if not old:return
        new=zip_file()
        if new:show(compare_releases(old,new))
    def update(stage=False):
        bundle=zip_file()
        if not bundle:return
        project=app.choose_game()
        if not project:return
        if not stage:show(inspect_update(bundle,project));return
        p=filedialog.asksaveasfilename(parent=win,title="Thư mục staging mới (không tồn tại)")
        if p:show(stage_update(bundle,project,p))
    def save(report):
        p=filedialog.asksaveasfilename(parent=win,defaultextension=".json")
        if p:
            with Path(p).open("x",encoding="utf-8") as f:json.dump(report, f,ensure_ascii=False,indent=2)
    for label,fn in [("So sánh 2 ZIP",compare),("Kiểm tra Godot",update),("Stage file mới",lambda:update(True)),("Lưu báo cáo",lambda:save(state["report"]))]:
        ttk.Button(bar,text=label,command=lambda fn=fn:run(fn)).pack(side="left",padx=4)
    check=ttk.Frame(tabs,padding=16);tabs.add(check,text="Nghiệm thu thủ công")
    ttk.Label(check,text="Chỉ chọn PASS nếu bạn đã kiểm tra thực tế.").pack(anchor="w")
    values={}
    for key,label in zip(CHECKS,("Giao diện Windows","EXE Windows","Godot import","Godot chạy scene","Muse thật","ComfyUI thật","Backup / restore")):
        row=ttk.Frame(check);row.pack(fill="x",pady=5);ttk.Label(row,text=label,width=26).pack(side="left")
        v=tk.StringVar(value="not_run");values[key]=v;ttk.Combobox(row,textvariable=v,values=("not_run","pass","fail"),state="readonly").pack(side="left")
    ttk.Button(check,text="Xuất biên bản nghiệm thu",command=lambda:run(lambda:save(acceptance({k:v.get() for k,v in values.items()})))).pack(anchor="w",pady=12)
