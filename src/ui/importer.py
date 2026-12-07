import tkinter as tk
from tkinter import ttk,messagebox
from src.godot.importer import scan,import_selected

def import_window(app):
    project=app.choose_game()
    if not project:return
    reg=app.registry
    win=tk.Toplevel(app.root);win.title("Import Existing Assets");win.geometry("1000x650");win.transient(app.root);win.grab_set()
    frame=ttk.Frame(win,padding=16);frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Import Existing Assets",style="Title.TLabel").pack(anchor="w")
    ttk.Label(frame,text="PNG 1–512 px, mỗi file một sheet; không tự cắt atlas, không sửa game. Chọn tối đa 100 file/lượt.").pack(anchor="w",pady=8)
    bar=ttk.Frame(frame);bar.pack(fill="x")
    query=tk.StringVar();ttk.Entry(bar,textvariable=query,width=40).pack(side="left")
    info=tk.StringVar();ttk.Label(frame,textvariable=info).pack(anchor="w",pady=8)
    f=ttk.Frame(frame);f.pack(fill="both",expand=True)
    tree=ttk.Treeview(f,columns=("path","size","state","detail"),show="headings",selectmode="extended")
    for k,label,w in (("path","Đường dẫn",440),("size","Kích thước",100),("state","Trạng thái",100),("detail","Chi tiết",270)):
        tree.heading(k,text=label);tree.column(k,width=w)
    scroll=ttk.Scrollbar(f,command=tree.yview);tree.configure(yscrollcommand=scroll.set);scroll.pack(side="right",fill="y");tree.pack(fill="both",expand=True)
    rows=[]
    def render():
        tree.delete(*tree.get_children())
        for i,r in enumerate(rows):
            if query.get().casefold() not in r["path"].casefold():continue
            tree.insert("","end",iid=str(i),values=(r["path"],f'{r["width"]}×{r["height"]}' if "width" in r else "",r["state"],r["detail"]))
        info.set(f"{len(rows)} PNG · {sum(r['state']=='ready' for r in rows)} có thể nhập")
    def refresh():
        nonlocal rows
        rows=scan(reg,project);render()
    def run():
        if reg is not app.registry:raise ValueError("Dự án đã thay đổi")
        selected=[rows[int(i)] for i in tree.selection()]
        if not selected:return
        if messagebox.askyesno("Nhập asset",f"Nhập {len(selected)} file vào hàng chờ duyệt?",parent=win):
            try:import_selected(reg,project,selected)
            finally:app.refresh();refresh()
    for label,fn in (("Lọc",render),("Quét lại",refresh),("Nhập đã chọn",run)):
        ttk.Button(bar,text=label,command=lambda fn=fn:app.guard(fn)).pack(side="left",padx=4)
    refresh()
