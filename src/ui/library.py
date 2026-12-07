"""Visual paginated catalog with bounded Tk image references."""
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from PIL import ImageTk
from src.core.cell_library import CellLibrary
from src.ui.theme import STATES

def library_window(app):
    reg=app.registry
    win=tk.Toplevel(app.root);win.title("Asset Library");win.geometry("1100x700");win.transient(app.root);win.grab_set()
    frame=ttk.Frame(win,padding=16);frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Asset Library · Production Suite",style="Title.TLabel").pack(anchor="w")
    bar=ttk.Frame(frame);bar.pack(fill="x",pady=10)
    query=tk.StringVar();ttk.Entry(bar,textvariable=query,width=26).pack(side="left",padx=4)
    combos={}
    for k,label in (("pack","Pack"),("category","Loại"),("status","Trạng thái")):
        ttk.Label(bar,text=label).pack(side="left");c=ttk.Combobox(bar,state="readonly",width=13);c.pack(side="left",padx=4);combos[k]=c
    info=tk.StringVar();ttk.Label(frame,textvariable=info).pack(anchor="w")
    area=ttk.Frame(frame);area.pack(fill="both",expand=True,pady=10)
    style=ttk.Style(win);style.configure("Library.Treeview",rowheight=76)
    tree=ttk.Treeview(area,style="Library.Treeview",columns=("name","sheet","state","path"),show="tree headings")
    tree.heading("#0",text="Preview");tree.column("#0",width=95,stretch=False)
    for k,label,w in (("name","Tên asset",180),("sheet","Sheet",150),("state","Trạng thái",100),("path","Đường dẫn",420)):
        tree.heading(k,text=label);tree.column(k,width=w)
    scroll=ttk.Scrollbar(area,command=tree.yview);tree.configure(yscrollcommand=scroll.set);scroll.pack(side="right",fill="y");tree.pack(fill="both",expand=True)
    footer=ttk.Frame(frame);footer.pack(fill="x")
    idx=None;facets={};page=0;images=[];shown=[]
    def filters():
        return dict(query=query.get(),**{k:facets[k][c.current()-1] if c.current()>0 else None for k,c in combos.items()})
    def render(reset=False):
        nonlocal page,shown
        if reset:page=0
        p=idx.page(**filters(),page=page);page=p["page"];shown=p["rows"]
        tree.delete(*tree.get_children());images.clear()
        for i,r in enumerate(shown):
            im=idx.thumbnail(r)
            args={}
            if im is not None:
                photo=ImageTk.PhotoImage(im,master=win);images.append(photo);args["image"]=photo
            tree.insert("","end",iid=str(i),text="" if args else "—",values=(r["name"],r["sheet"],STATES.get(r["status"],r["status"]),r["path"]),**args)
        info.set(f"{p['total']:,} asset · Trang {page+1}/{p['pages']} · "+", ".join(f"{STATES.get(k,k)}: {v}" for k,v in p["counts"].items()))
    def refresh():
        nonlocal idx,facets
        if app.registry is not reg:raise ValueError("Dự án đã thay đổi")
        idx=CellLibrary(reg);facets=idx.facets()
        for k,c in combos.items():c.configure(values=["Tất cả",*[v or "(Không pack)" for v in facets[k]]]);c.current(0)
        render(True)
    def move(n):
        nonlocal page
        page+=n;render()
    def save():
        p=filedialog.asksaveasfilename(parent=win,defaultextension=".json",filetypes=[("JSON","*.json")])
        if p:messagebox.showinfo("Asset Library",f"Đã xuất {idx.export(p,**filters())} asset",parent=win)
    def copy_path():
        sel=tree.selection()
        if sel:
            win.clipboard_clear();win.clipboard_append("res://"+shown[int(sel[0])]["path"])
    for label,fn in (("Tìm",lambda:render(True)),("Làm mới",refresh),("Xuất JSON",save)):
        ttk.Button(footer,text=label,command=lambda fn=fn:app.guard(fn)).pack(side="right",padx=3)
    for label,fn in (("Trang trước",lambda:move(-1)),("Trang sau",lambda:move(1)),("Sao chép res://",copy_path)):
        ttk.Button(footer,text=label,command=fn).pack(side="left",padx=4)
    bar.winfo_children()[0].bind("<Return>",lambda e:render(True))
    for c in combos.values():c.bind("<<ComboboxSelected>>",lambda e:render(True))
    refresh()
