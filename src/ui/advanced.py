import tkinter as tk
from tkinter import ttk, simpledialog, filedialog, messagebox
from PIL import Image,ImageTk
from src.factory.character import profiles,save_profile,character_plan
from src.godot.world import tile_preview
from src.ui.visual import checker

def character_window(app):
    win=tk.Toplevel(app.root);win.title("Character Studio 2.0");win.geometry("680x750");win.transient(app.root);win.grab_set()
    name=tk.StringVar();palette=tk.StringVar();identity=tk.StringVar();action=tk.StringVar(value="walk");reference=tk.StringVar();ref_preview=ttk.Label(win)
    ttk.Label(win,text="Hồ sơ nhân vật").pack()
    combo=ttk.Combobox(win,values=[p["name"] for p in profiles(app.registry)]);combo.pack(fill="x")
    for title,var in [("Tên",name),("Bảng màu",palette),("Nhận diện cố định (tóc, mắt, dáng, phụ kiện)",identity)]:
        ttk.Label(win,text=title).pack();ttk.Entry(win,textvariable=var).pack(fill="x")
    ttk.Label(win,text="Ngoại hình, trang phục và đặc điểm nhận diện").pack()
    desc=tk.Text(win,height=6);desc.pack(fill="x")
    ttk.Button(win,text="Chọn ảnh tham chiếu local",command=lambda:reference.set(filedialog.askopenfilename(parent=win,filetypes=[("Images","*.png *.jpg *.webp")]))).pack()
    ttk.Label(win,textvariable=reference,wraplength=600).pack()
    ref_preview.pack()
    def view_reference(path):
        if path and path.is_file():
            with Image.open(path) as im:ref_preview.photo=ImageTk.PhotoImage(checker(im,(128,100)))
            ref_preview.configure(image=ref_preview.photo)
        else:ref_preview.configure(image="")
    reference.trace_add("write",lambda *_:view_reference(__import__("pathlib").Path(reference.get()) if reference.get() else None))
    def load(*_):
        for p in profiles(app.registry):
            if p["name"]==combo.get():
                name.set(p["name"]);palette.set(p.get("palette",""));identity.set(p.get("identity",""));desc.delete("1.0","end");desc.insert("1.0",p["description"]);reference.set("");view_reference(app.registry.root/"characters"/p.get("reference",""));break
    def save(plan=False):
        try:
            p=save_profile(app.registry,name.get(),desc.get("1.0","end").strip(),palette.get(),reference.get() or None,identity.get())
            if plan:app.registry.load_plan(character_plan(p,action.get()));app.refresh()
            combo.configure(values=[p["name"] for p in profiles(app.registry)])
            messagebox.showinfo("Đã lưu","Hồ sơ đã lưu. Ảnh tham chiếu chỉ lưu local; prompt sử dụng mô tả.",parent=win)
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    combo.bind("<<ComboboxSelected>>",load)
    ttk.Button(win,text="Lưu hồ sơ",command=save).pack(pady=5)
    ttk.Combobox(win,textvariable=action,values=["walk","idle","run","attack","use tool","cast spell","hurt","celebrate"],state="readonly").pack(pady=4)
    ttk.Button(win,text="Lưu và lập portrait + hành động",command=lambda:save(True),style="Primary.TButton").pack()

def world_window(app,sheet):
    _,spec=app.registry.get(sheet)
    if spec.get("category")!="tileset":raise ValueError("Chọn tileset")
    images=[]
    for p in app.registry.cells(sheet):
        with Image.open(p) as im:images.append(im.convert("RGBA"))
    win=tk.Toplevel(app.root);win.title("Tileset preview");win.geometry("700x650")
    layout=[[0]*8 for _ in range(8)]
    choice=ttk.Combobox(win,values=[f"{i}: {c['name']}" for i,c in enumerate(spec["cells"])],state="readonly");choice.pack(fill="x");choice.current(0)
    canvas=tk.Canvas(win,width=512,height=512);canvas.pack()
    info=tk.StringVar();ttk.Label(win,textvariable=info).pack()
    def refresh():
        im,warnings=tile_preview(images,layout);canvas.photo=ImageTk.PhotoImage(im.resize((512,512),Image.Resampling.NEAREST));canvas.delete("all");canvas.create_image(0,0,anchor="nw",image=canvas.photo);info.set(f"{len(warnings)} cạnh không trùng pixel (tham khảo)")
    def click(e):
        if 0<=e.x<512 and 0<=e.y<512:layout[e.y//64][e.x//64]=choice.current();refresh()
    canvas.bind("<Button-1>",click);refresh()

def timeline_window(app,sheet):
    row,spec=app.registry.get(sheet)
    if spec.get("category")!="animation":raise ValueError("Chọn animation")
    paths=app.registry.cells(sheet)
    if not all(p.exists() for p in paths):raise ValueError("Chưa có ảnh")
    win=tk.Toplevel(app.root);win.title("Animation timeline");win.geometry("720x720")
    win.transient(app.root);win.grab_set()
    fps=tk.IntVar(value=spec.get("fps",8));direction=ttk.Combobox(win,values=["down","left","right","up"],state="readonly");direction.pack();direction.current(0)
    order=sorted(range(spec["cols"]),key=lambda i:spec["cells"][i].get("timeline_frame",i))
    sequence=ttk.Entry(win);sequence.insert(0,",".join(map(str,order)));sequence.pack()
    ttk.Label(win,text="Thứ tự frame (0 đến n-1), phân cách dấu phẩy").pack()
    ttk.Spinbox(win,from_=1,to=30,textvariable=fps).pack()
    image=ttk.Label(win);image.pack(expand=True)
    onion=tk.BooleanVar();ttk.Checkbutton(win,text="Onion skin",variable=onion).pack()
    playing=tk.BooleanVar(value=True);ttk.Checkbutton(win,text="Phát animation",variable=playing).pack()
    cache=[]
    for p in paths:
        with Image.open(p) as im:cache.append(im.convert("RGBA"))
    frame=0;timer=None
    def get_order():
        seq=list(map(int,sequence.get().split(",")))
        if sorted(seq)!=list(range(spec["cols"])):raise ValueError("Sai thứ tự")
        return seq
    strip=ttk.Frame(win);strip.pack(fill="x",padx=8)
    selected=tk.IntVar(value=0)
    def redraw_strip():
        for child in strip.winfo_children():child.destroy()
        try:seq=get_order()
        except ValueError:return
        for pos,i in enumerate(seq):
            with Image.open(paths[direction.current()*spec["cols"]+i]) as im:
                im=im.resize((im.width*3,im.height*3),Image.Resampling.NEAREST)
                photo=ImageTk.PhotoImage(checker(im,(64,64)))
            b=ttk.Radiobutton(strip,text=str(i+1),image=photo,compound="top",variable=selected,value=pos);b.photo=photo;b.pack(side="left",expand=True)
    def shift(delta):
        seq=get_order();i=selected.get();j=i+delta
        if 0<=i<len(seq) and 0<=j<len(seq):
            seq[i],seq[j]=seq[j],seq[i];sequence.delete(0,"end");sequence.insert(0,",".join(map(str,seq)));selected.set(j);redraw_strip()
    controls=ttk.Frame(win);controls.pack()
    ttk.Button(controls,text="← Frame",command=lambda:shift(-1)).pack(side="left")
    ttk.Button(controls,text="Frame →",command=lambda:shift(1)).pack(side="left")
    direction.bind("<<ComboboxSelected>>",lambda _:redraw_strip())
    sequence.bind("<Return>",lambda _:redraw_strip());redraw_strip()
    def frames():
        seq=get_order();offset=direction.current()*spec["cols"]
        return [cache[offset+i] for i in seq]
    def tick():
        nonlocal frame,timer
        try:
            imgs=frames();index=frame%len(imgs) if playing.get() else min(selected.get(),len(imgs)-1);im=imgs[index]
            if onion.get():im=Image.blend(imgs[(index-1)%len(imgs)],im,.65)
            im=im.resize((im.width*5,im.height*5),Image.Resampling.NEAREST);image.photo=ImageTk.PhotoImage(checker(im,(240,240)));image.configure(image=image.photo)
            if playing.get():frame+=1
        except Exception:pass
        try:delay=1000//max(1,min(30,fps.get()))
        except Exception:delay=125
        timer=win.after(delay,tick)
    def save():
        try:app.registry.animation_settings(sheet,fps.get(),get_order());app.refresh()
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    def gif():
        try:
            imgs=frames();p=filedialog.asksaveasfilename(parent=win,defaultextension=".gif")
            if p:imgs[0].save(p,save_all=True,append_images=imgs[1:],duration=1000//max(1,min(30,fps.get())),loop=0,disposal=2)
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    def close():
        if timer:win.after_cancel(timer)
        win.destroy()
    ttk.Button(win,text="Lưu timeline",command=save,state="normal" if row["status"]=="review" else "disabled").pack()
    ttk.Button(win,text="Xuất GIF preview",command=gif).pack()
    win.protocol("WM_DELETE_WINDOW",close);tick()
