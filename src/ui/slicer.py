import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from pathlib import Path
from PIL import Image,ImageTk,ImageDraw
from src.processing.slicer import open_source,grid_regions

def slicer_window(app,sid):
    row,s=app.registry.get(sid)
    if row["status"]!="pending":raise ValueError("Chọn atlas chờ tạo")
    p=filedialog.askopenfilename(filetypes=[("Ảnh","*.png *.jpg *.jpeg *.webp")])
    if not p:return
    with open(p,"rb") as f:
        from src.core.registry import MAX_IMAGE
        raw=f.read(MAX_IMAGE+1)
    im=open_source(raw)
    win=tk.Toplevel(app.root);win.title("Smart Grid Slicer");win.geometry("900x720");win.transient(app.root);win.grab_set()
    ttk.Label(win,text=f"{sid} · {s['cols']} cột × {s['rows']} hàng",style="Title.TLabel").pack(pady=8)
    bar=ttk.Frame(win);bar.pack(fill="x",padx=10)
    values=[]
    for label in ("Lề X","Lề Y","Khe X","Khe Y"):
        ttk.Label(bar,text=label).pack(side="left",padx=4)
        v=tk.StringVar(value="0");values.append(v);ttk.Spinbox(bar,from_=0,to=4096,textvariable=v,width=6).pack(side="left")
    trim=tk.BooleanVar();ttk.Checkbutton(bar,text="Cắt lề alpha (đổi điểm neo)",variable=trim).pack(side="left",padx=8)
    note=tk.StringVar();ttk.Label(win,textvariable=note).pack(pady=5)
    image=ttk.Label(win);image.pack(fill="both",expand=True)
    state={}
    def boxes():return grid_regions(im,s["rows"],s["cols"],*(int(v.get()) for v in values),trim=trim.get())
    def preview():
        state.clear()
        try:
            regions=boxes();view=im.copy();view.thumbnail((850,510),Image.Resampling.NEAREST)
            sx=view.width/im.width;sy=view.height/im.height;draw=ImageDraw.Draw(view)
            for i,(a,b,c,d) in enumerate(regions):
                xy=(int(a*sx),int(b*sy),max(int(a*sx),int(c*sx)-1),max(int(b*sy),int(d*sy)-1))
                draw.rectangle(xy,outline="#ff8800",width=2);draw.text((xy[0]+2,xy[1]+2),str(i+1),fill="#ff8800")
            image.photo=ImageTk.PhotoImage(view);image.configure(image=image.photo)
            state["regions"]=regions;note.set(f"{len(regions)} ô · kiểm tra thứ tự và điểm neo trước khi nhập")
        except Exception as e:note.set(str(e));image.configure(image="")
    def save():
        try:
            regions=boxes()
            if regions!=state.get("regions"):preview();return
            if messagebox.askyesno("Nhập","Xác nhận mapping đã xem?",parent=win):
                app.registry.ingest(sid,raw,regions);app.refresh();win.destroy()
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    ttk.Button(win,text="Xem trước",command=preview).pack(pady=4);ttk.Button(win,text="Nhập atlas",command=save).pack(pady=4);preview()
