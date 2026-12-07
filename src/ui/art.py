import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image,ImageTk
from src.processing.image_tools import load_palette,save_palette,color_report,compose_layers
from src.ui.visual import checker

def palette_window(app):
    win=tk.Toplevel(app.root);win.title("Bright Cozy · Bảng màu dự án");win.geometry("650x420")
    values=tk.StringVar(value=" ".join(load_palette(app.registry.root)))
    ttk.Label(win,text="Bảng màu chung · HEX RGB",style="Title.TLabel").pack(pady=12)
    ttk.Entry(win,textvariable=values).pack(fill="x",padx=16,pady=8)
    swatches=tk.Frame(win);swatches.pack(fill="x",padx=16)
    status=tk.StringVar();ttk.Label(win,textvariable=status,wraplength=600).pack(pady=12)
    def save():
        try:
            colors=values.get().split();save_palette(app.registry.root,colors)
            for child in swatches.winfo_children():child.destroy()
            for i,c in enumerate(colors):tk.Label(swatches,bg=c,width=4,height=2).grid(row=i//12,column=i%12)
            status.set("Đã lưu bảng màu chung")
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    def audit():
        try:
            paths=app.registry.cells(app.selected())
            reports=[]
            for p,on in zip(paths,enabled):
                if not on:continue
                with Image.open(p) as im:reports.append(color_report(im,values.get().split()))
            n=sum(r["visible"] for r in reports);out=sum(r["outside"] for r in reports)
            status.set(f"{len(reports)} ô · pixel gần bảng màu: {100*(n-out)/max(1,n):.1f}% (ngưỡng RGB 30). Chỉ là chỉ số màu, không đánh giá nội dung/phong cách.")
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    ttk.Button(win,text="Lưu bảng màu",command=save).pack(pady=5)
    ttk.Button(win,text="Kiểm tra atlas đang chọn",command=audit).pack(pady=5)
    save()

def layer_window(app):
    win=tk.Toplevel(app.root);win.title("Character Layer Studio");win.geometry("700x650")
    win.transient(app.root);win.grab_set()
    ttk.Label(win,text="Ghép lớp nhân vật · dưới → trên",style="Title.TLabel").pack(pady=12)
    ttk.Label(win,text="Base, trang phục, tóc, phụ kiện: PNG cùng kích thước và khớp frame.").pack()
    paths=[];enabled=[];lst=tk.Listbox(win,height=7);lst.pack(fill="x",padx=16,pady=8)
    preview=ttk.Label(win);preview.pack(pady=8)
    state={}
    def render():
        state.clear();preview.configure(image="",text="")
        lst.delete(0,"end")
        for p,on in zip(paths,enabled):lst.insert("end",("✓ " if on else "– ")+str(p))
        if not paths:return
        try:
            images=[]
            for p,on in zip(paths,enabled):
                if not on:continue
                with Image.open(p) as im:
                    if im.width*im.height>4_000_000:raise ValueError("Layer too large")
                    images.append(im.convert("RGBA"))
            if not images:return
            state["image"]=compose_layers(images)
            preview.photo=ImageTk.PhotoImage(checker(state["image"],(360,320)));preview.configure(image=preview.photo)
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    def add():
        p=filedialog.askopenfilename(parent=win,filetypes=[("PNG","*.png")])
        if p:paths.append(p);enabled.append(True);render()
    def remove():
        if lst.curselection():
            i=lst.curselection()[0];paths.pop(i);enabled.pop(i);render()
    def move(delta):
        if not lst.curselection():return
        i=lst.curselection()[0];j=i+delta
        if 0<=j<len(paths):paths[i],paths[j]=paths[j],paths[i];enabled[i],enabled[j]=enabled[j],enabled[i];render();lst.selection_set(j)
    def toggle():
        if lst.curselection():
            i=lst.curselection()[0];enabled[i]=not enabled[i];render();lst.selection_set(i)
    def export():
        if "image" not in state:return
        p=filedialog.asksaveasfilename(parent=win,defaultextension=".png",filetypes=[("PNG","*.png")])
        if p:state["image"].save(p,format="PNG")
    bar=ttk.Frame(win);bar.pack()
    for label,cmd in [("Thêm lớp",add),("Xóa lớp",remove),("Ẩn/hiện",toggle),("Lên",lambda:move(-1)),("Xuống",lambda:move(1)),("Lưu PNG",export)]:ttk.Button(bar,text=label,command=cmd).pack(side="left",padx=2)
