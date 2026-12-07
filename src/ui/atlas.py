import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from PIL import Image,ImageDraw,ImageTk
from src.processing.atlas_import import read_atlas,prepare,import_atlas
from src.processing.slicer import open_source

def atlas_import_window(app):
    path=filedialog.askopenfilename(title="Chọn Sprite Sheet",filetypes=[("Images","*.png *.webp *.jpg *.jpeg")])
    if not path:return
    reg=app.registry
    win=tk.Toplevel(app.root);win.title("Sprite Sheet Import V400");win.geometry("1000x730");win.transient(app.root);win.grab_set()
    outer=ttk.Frame(win,padding=14);outer.pack(fill="both",expand=True)
    ttk.Label(outer,text="Sprite Sheet Import",style="Title.TLabel").pack(anchor="w")
    ttk.Label(outer,text="Đặt lưới, xem vị trí cắt và đường dẫn. Ảnh gốc không bị thay đổi.").pack(anchor="w",pady=6)
    bar=ttk.Frame(outer);bar.pack(fill="x")
    defaults=[("ID","character"),("Hàng","4"),("Cột","4"),("Lề X","0"),("Lề Y","0"),("Gap X","0"),("Gap Y","0"),("FPS","8")]
    vars={}
    for i,(label,value) in enumerate(defaults):
        ttk.Label(bar,text=label).grid(row=0,column=i,sticky="w",padx=3)
        v=tk.StringVar(value=value);vars[label]=v
        ttk.Entry(bar,textvariable=v,width=18 if i==0 else 7).grid(row=1,column=i,padx=3,sticky="ew")
    opts=ttk.Frame(outer);opts.pack(fill="x",pady=8)
    mode=tk.StringVar(value="animation");ttk.Combobox(opts,textvariable=mode,values=("sprites","animation"),state="readonly",width=14).pack(side="left")
    ttk.Label(opts,text="Tên track theo từng hàng:").pack(side="left",padx=8)
    directions=tk.StringVar(value="down,left,right,up");ttk.Entry(opts,textvariable=directions,width=38).pack(side="left")
    info=tk.StringVar(value="Hãy xem trước trước khi nhập");ttk.Label(outer,textvariable=info).pack(anchor="w")
    view=ttk.Frame(outer);view.pack(fill="both",expand=True)
    preview=ttk.Label(view);preview.pack(side="left",fill="both",expand=True)
    tree=ttk.Treeview(view,columns=("name","path"),show="headings",height=15)
    tree.heading("name",text="Ô");tree.heading("path",text="Đường dẫn xuất");tree.column("name",width=55);tree.column("path",width=380)
    scroll=ttk.Scrollbar(view,command=tree.yview);tree.configure(yscrollcommand=scroll.set);scroll.pack(side="right",fill="y");tree.pack(side="right",fill="both",expand=True)
    state={}
    def fields():
        return (vars["ID"].get(),*(int(vars[k].get()) for k in ("Hàng","Cột","Lề X","Lề Y","Gap X","Gap Y")),mode.get(),directions.get(),int(vars["FPS"].get()))
    def show():
        state.clear()
        raw=read_atlas(path);args=fields();spec,boxes,digest=prepare(raw,*args)
        im=open_source(raw);scale=min(440/im.width,440/im.height)
        w,h=max(1,round(im.width*scale)),max(1,round(im.height*scale))
        bg=Image.new("RGBA",(w,h),"#303744");bg.alpha_composite(im.resize((w,h),Image.Resampling.NEAREST))
        draw=ImageDraw.Draw(bg)
        for i,(a,b,c,d) in enumerate(boxes):
            draw.rectangle((round(a*scale),round(b*scale),max(round(a*scale),round(c*scale)-1),max(round(b*scale),round(d*scale)-1)),outline="#55e6bd")
        preview.image=ImageTk.PhotoImage(bg);preview.configure(image=preview.image)
        tree.delete(*tree.get_children())
        for i,c in enumerate(spec["cells"]):tree.insert("","end",values=(i+1,c["path"]))
        info.set(f"{len(boxes)} ô · {spec['width']}×{spec['height']} px/ô · Chờ xác nhận")
        state.update(args=args,spec=spec,boxes=boxes,digest=digest)
    def run():
        if reg is not app.registry:raise ValueError("Dự án đã thay đổi")
        if not state or fields()!=state["args"]:raise ValueError("Cấu hình thay đổi; xem trước lại")
        raw=read_atlas(path)
        if not messagebox.askyesno("Nhập Sprite Sheet","Nhập vào hàng chờ duyệt? Không tự xuất game.",parent=win):return
        import_atlas(reg,raw,state["spec"],state["boxes"],state["digest"])
        app.refresh();win.destroy()
    buttons=ttk.Frame(outer);buttons.pack(fill="x",pady=8)
    ttk.Button(buttons,text="Xem trước lưới",command=lambda:app.guard(show)).pack(side="left")
    ttk.Button(buttons,text="Nhập vào Review",style="Primary.TButton",command=lambda:app.guard(run)).pack(side="right")
