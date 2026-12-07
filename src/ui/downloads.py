import tkinter as tk
from tkinter import ttk,filedialog,messagebox,colorchooser
from pathlib import Path
from PIL import Image,ImageTk
from src.processing.downloads import match_downloads,import_mapped,save_pixels,qc_project
from src.ui.visual import checker

def downloads_window(app):
    win=tk.Toplevel(app.root);win.title("Download Inbox · Mapping");win.geometry("1000x650");win.transient(app.root);win.grab_set()
    files=[];mapping={};pending=[r["id"] for r in app.registry.rows() if r["status"]=="pending"]
    bar=ttk.Frame(win,padding=12);bar.pack(fill="x")
    ttk.Label(bar,text="Chọn thư mục ảnh · chỉ gợi ý tên khớp ID chính xác",style="Muted.TLabel").pack(side="left")
    tree=ttk.Treeview(win,columns=("target",),show="tree headings",selectmode="browse");tree.heading("#0",text="Tên ảnh nguồn");tree.heading("target",text="Sheet ID");tree.column("#0",width=480);tree.column("target",width=350);tree.pack(fill="both",expand=True,padx=12)
    bottom=ttk.Frame(win,padding=12);bottom.pack(fill="x")
    choice=ttk.Combobox(bottom,values=pending,width=40);choice.pack(side="left")
    preview=ttk.Label(bottom);preview.pack(side="right")
    def scan():
        p=filedialog.askdirectory(parent=win,initialdir=str(Path.home()/"Downloads"))
        if not p:return
        files[:]=match_downloads(app.registry,p);mapping.clear();tree.delete(*tree.get_children())
        for i,f in enumerate(files):
            if f["suggestion"]:mapping[i]=f["suggestion"]
            tree.insert("","end",iid=str(i),text=f["path"].name,values=(mapping.get(i,"Chưa gán"),))
    def select(_):
        if not tree.selection():return
        i=int(tree.selection()[0]);choice.set(mapping.get(i,""))
        try:
            with Image.open(files[i]["path"]) as im:
                if im.width*im.height>32_000_000:raise ValueError("Image too large")
                preview.photo=ImageTk.PhotoImage(checker(im,(150,110)));preview.configure(image=preview.photo,text="")
        except Exception:preview.configure(image="",text="Không xem được")
    def assign():
        if not tree.selection():return
        i=int(tree.selection()[0]);id=choice.get().strip()
        if id and id not in pending:messagebox.showerror("Lỗi","ID không có trong danh sách pending",parent=win);return
        if id and id in mapping.values() and mapping.get(i)!=id:messagebox.showerror("Lỗi","Sheet đã được gán cho ảnh khác",parent=win);return
        if id:mapping[i]=id
        else:mapping.pop(i,None)
        tree.item(str(i),values=(id or "Chưa gán",))
    def run():
        if not mapping:return
        if not messagebox.askyesno("Nhập",f"Nhập {len(mapping)} ảnh theo mapping hiện tại? Kiểm tra nội dung và thứ tự trước khi duyệt.",parent=win):return
        try:
            results=import_mapped(app.registry,[(sid,files[i]["path"]) for i,sid in mapping.items()])
            errors=[f"{i}: {e}" for i,e in results if e]
            app.refresh();messagebox.showinfo("Nhập ảnh",f"Thành công {len(results)-len(errors)}/{len(results)}\n"+"\n".join(errors[:10]),parent=win);win.destroy()
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    ttk.Button(bar,text="Chọn thư mục",command=scan).pack(side="right")
    ttk.Button(bottom,text="Gán / bỏ gán",command=assign).pack(side="left",padx=5)
    ttk.Button(bottom,text="Nhập ảnh đã gán",command=run,style="Primary.TButton").pack(side="left")
    tree.bind("<<TreeviewSelect>>",select)

def pixel_window(app,sheet):
    row,spec=app.registry.get(sheet)
    if row["status"]!="review":raise ValueError("Chọn sheet review")
    win=tk.Toplevel(app.root);win.title("Pixel Editor");win.geometry("920x750");win.transient(app.root);win.grab_set()
    bar=ttk.Frame(win,padding=8);bar.pack(fill="x")
    choice=ttk.Combobox(bar,values=[f"{i+1}: {c['name']}" for i,c in enumerate(spec["cells"])],state="readonly",width=35);choice.pack(side="left");choice.current(0)
    canvas=tk.Canvas(win,width=560,height=560,bg="#dce5db",highlightthickness=0);canvas.pack()
    color=tk.StringVar(value="#367a58");erase=tk.BooleanVar();fill=tk.BooleanVar();state={}
    def render():
        im=state["im"];scale=max(1,min(560//im.width,560//im.height));state["scale"]=scale
        display=im.resize((im.width*scale,im.height*scale),Image.Resampling.NEAREST)
        bg=checker(display,display.size);canvas.photo=ImageTk.PhotoImage(bg);canvas.delete("all");canvas.create_image(0,0,image=canvas.photo,anchor="nw")
    def load(*_):
        with Image.open(app.registry.cells(sheet)[choice.current()]) as im:state["im"]=im.convert("RGBA")
        state["dirty"]=False;state["index"]=choice.current();state["history"]=[];render()
    def draw(e):
        from PIL import ImageColor
        x,y=e.x//state["scale"],e.y//state["scale"];im=state["im"]
        if 0<=x<im.width and 0<=y<im.height:
            value=(0,0,0,0) if erase.get() else (*ImageColor.getrgb(color.get()),255)
            if fill.get():
                from src.processing.design_tools import flood_fill
                flood_fill(im,(x,y),value)
            else:im.putpixel((x,y),value)
            state["dirty"]=True;render()
    def stroke(e):
        state["history"].append(state["im"].copy())
        if len(state["history"])>20:state["history"].pop(0)
        draw(e)
    def undo():
        if state["history"]:
            state["im"]=state["history"].pop();state["dirty"]=True;render()
    def eyedrop(e):
        x,y=e.x//state["scale"],e.y//state["scale"];im=state["im"]
        if 0<=x<im.width and 0<=y<im.height:
            r,g,b,a=im.getpixel((x,y));color.set(f"#{r:02x}{g:02x}{b:02x}");erase.set(a==0)
    def pick():
        c=colorchooser.askcolor(color.get(),parent=win)[1]
        if c:color.set(c)
    def save():
        try:save_pixels(app.registry,sheet,state["index"],state["im"]);state["dirty"]=False;messagebox.showinfo("Pixel Editor","Đã lưu ô, atlas gốc không đổi.",parent=win)
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    ttk.Button(bar,text="Màu",command=pick).pack(side="left",padx=4);ttk.Checkbutton(bar,text="Tẩy",variable=erase).pack(side="left");ttk.Checkbutton(bar,text="Tô vùng",variable=fill).pack(side="left")
    ttk.Button(bar,text="Lưu ô",command=save).pack(side="left")
    ttk.Button(bar,text="Undo",command=undo).pack(side="left")
    ttk.Button(bar,text="Nạp lại ô",command=lambda:load() if discard() else None).pack(side="left")
    def discard():
        return not state.get("dirty") or messagebox.askyesno("Chưa lưu","Bỏ thay đổi chưa lưu?",parent=win)
    def change(_):
        if discard():load()
        else:choice.current(state["index"])
    def close():
        if discard():win.destroy()
    choice.bind("<<ComboboxSelected>>",change);win.protocol("WM_DELETE_WINDOW",close);canvas.bind("<Button-1>",stroke);canvas.bind("<Button-3>",eyedrop);canvas.bind("<B1-Motion>",draw);load()
