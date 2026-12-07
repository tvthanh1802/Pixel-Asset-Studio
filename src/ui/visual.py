"""Gallery and mouse-based cell editor."""
import tkinter as tk
import json
from tkinter import ttk,messagebox
from PIL import Image,ImageTk,ImageDraw
from src.processing.image_tools import crop_from_display, remove_border_background
from src.processing.image_tools import detect_regions,load_palette

def checker(im, size):
    im=im.convert("RGBA");im.thumbnail(size,Image.Resampling.NEAREST)
    bg=Image.new("RGBA",size,"#e7ece4");draw=ImageDraw.Draw(bg)
    for y in range(0,size[1],12):
        for x in range(0,size[0],12):
            if (x//12+y//12)%2:draw.rectangle((x,y,x+11,y+11),fill="#cdd8cc")
    bg.alpha_composite(im,((size[0]-im.width)//2,(size[1]-im.height)//2));return bg

def gallery(app):
    win=tk.Toplevel(app.root);win.title("Visual Asset Library");win.geometry("900x660");win.transient(app.root);win.grab_set()
    state={"page":0};photos=[]
    query=tk.StringVar();label=tk.StringVar();status=tk.StringVar(value="Tất cả");category=tk.StringVar(value="Tất cả")
    bar=ttk.Frame(win,padding=8);bar.pack(fill="x")
    ttk.Entry(bar,textvariable=query).pack(side="left",fill="x",expand=True)
    ttk.Label(bar,textvariable=label).pack(side="right")
    ttk.Combobox(bar,textvariable=status,values=["Tất cả","review","approved","exported"],state="readonly",width=12).pack(side="right",padx=8)
    categories=sorted({json.loads(r["spec"]).get("category","other") for r in app.registry.rows()})
    ttk.Combobox(bar,textvariable=category,values=["Tất cả",*categories],state="readonly",width=12).pack(side="right")
    grid=ttk.Frame(win,padding=8);grid.pack(fill="both",expand=True)
    def refresh():
        for child in grid.winfo_children():child.destroy()
        photos.clear()
        rows=[r for r in app.registry.rows() if query.get().lower() in r["id"].lower() and r["status"]!="pending" and (status.get()=="Tất cả" or status.get()==r["status"]) and (category.get()=="Tất cả" or category.get()==json.loads(r["spec"]).get("category","other"))]
        count=max(1,(len(rows)+11)//12);state["page"]=min(state["page"],count-1)
        label.set(f"{len(rows)} atlas · {state['page']+1}/{count}")
        for i,r in enumerate(rows[state["page"]*12:state["page"]*12+12]):
            card=ttk.Frame(grid,padding=6);card.grid(row=i//4,column=i%4,sticky="nsew")
            p=app.registry.root/"review"/r["id"]/"atlas.png"
            if p.is_file():
                with Image.open(p) as im:photo=ImageTk.PhotoImage(checker(im,(160,125)))
                photos.append(photo);ttk.Label(card,image=photo).pack()
            def choose(id=r["id"]):
                app.search.set(id);app.filter.set("Tất cả");app.tree.selection_set(id);app.tree.see(id);app.preview();win.destroy()
            ttk.Label(card,text=r["status"]+" · "+str(len(json.loads(r["spec"])["cells"]))+" ô").pack()
            ttk.Button(card,text=r["id"],command=choose).pack(fill="x")
        for col in range(4):grid.columnconfigure(col,weight=1)
    def move(n):state["page"]=max(0,state["page"]+n);refresh()
    foot=ttk.Frame(win);foot.pack(fill="x")
    ttk.Button(foot,text="Trang trước",command=lambda:move(-1)).pack(side="left")
    ttk.Button(foot,text="Trang sau",command=lambda:move(1)).pack(side="right")
    query.trace_add("write",lambda *_:refresh());status.trace_add("write",lambda *_:refresh());category.trace_add("write",lambda *_:refresh());refresh()

def editor(app,sheet_id):
    row,spec=app.registry.get(sheet_id)
    if row["status"]!="review":raise ValueError("Cần atlas ở trạng thái review")
    win=tk.Toplevel(app.root);win.title("Smart Sprite Slicer");win.geometry("1000x700");win.transient(app.root);win.grab_set()
    atlas=Image.open(app.registry.root/"review"/sheet_id/"atlas.png").convert("RGBA")
    paths=app.registry.cells(sheet_id)
    left=ttk.Frame(win,padding=8);left.pack(side="left",fill="both",expand=True)
    right=ttk.Frame(win,padding=12);right.pack(side="right",fill="y")
    canvas=tk.Canvas(left,width=600,height=550,bg="#dce5db",highlightthickness=0);canvas.pack(fill="both",expand=True)
    scale=min(580/atlas.width,530/atlas.height);size=(max(1,round(atlas.width*scale)),max(1,round(atlas.height*scale)))
    photo=ImageTk.PhotoImage(atlas.resize(size,Image.Resampling.NEAREST));canvas.photo=photo;canvas.create_image(0,0,image=photo,anchor="nw")
    if "source_regions" in spec:
        for a,b,c,d in spec["source_regions"]:
            canvas.create_rectangle(a*scale,b*scale,c*scale,d*scale,outline="#7ac99a")
    else:
        for x in range(1,spec["cols"]):canvas.create_line(x*size[0]/spec["cols"],0,x*size[0]/spec["cols"],size[1],fill="#7ac99a")
        for y in range(1,spec["rows"]):canvas.create_line(0,y*size[1]/spec["rows"],size[0],y*size[1]/spec["rows"],fill="#7ac99a")
    choice=ttk.Combobox(right,state="readonly",values=[f"{i+1}: {c['name']}" for i,c in enumerate(spec["cells"])],width=30);choice.pack(fill="x");choice.current(0)
    preview=ttk.Label(right);preview.pack(pady=8)
    box=tk.StringVar();ttk.Entry(right,textvariable=box).pack(fill="x")
    ttk.Label(right,text="Kéo chuột trên atlas để chọn vùng cắt").pack()
    bg=tk.BooleanVar();trim=tk.BooleanVar();colors=tk.StringVar(value="0")
    ttk.Checkbutton(right,text="Xóa nền viền",variable=bg).pack(anchor="w")
    ttk.Checkbutton(right,text="Cắt lề trong suốt",variable=trim).pack(anchor="w")
    ttk.Label(right,text="Số màu (0 = giữ nguyên)").pack(anchor="w")
    ttk.Combobox(right,textvariable=colors,values=["0","8","16","32","64","128"],state="readonly").pack(fill="x")
    use_palette=tk.BooleanVar()
    ttk.Checkbutton(right,text="Áp bảng màu dự án",variable=use_palette).pack(anchor="w")
    regions=[]
    region_choice=ttk.Combobox(right,state="readonly",width=30);region_choice.pack(fill="x")
    def detect():
        try:
            regions[:]=detect_regions(remove_border_background(atlas) if bg.get() else atlas)
            region_choice.configure(values=[f"{i+1}: {b}" for i,b in enumerate(regions)])
            canvas.delete("detected")
            for b in regions:canvas.create_rectangle(*(v*scale for v in b),outline="#e9a23b",tags="detected")
            status.set(f"{len(regions)} vùng; chọn vùng rồi chọn ô đích. Kiểm tra thủ công.")
        except Exception as e:status.set(str(e))
    def pick_region(_):
        i=region_choice.current()
        if 0<=i<len(regions):box.set(",".join(map(str,regions[i])))
    region_choice.bind("<<ComboboxSelected>>",pick_region)
    ttk.Button(right,text="Phát hiện vùng sprite",command=detect).pack(fill="x")
    status=tk.StringVar();ttk.Label(right,textvariable=status,wraplength=300).pack(fill="x",pady=8)
    drag={}
    def start(e):drag["start"]=(e.x,e.y)
    def move(e):
        if "start" not in drag:return
        canvas.delete("selection");canvas.create_rectangle(*drag["start"],e.x,e.y,outline="#ffad39",width=2,tags="selection")
    def end(e):
        if "start" not in drag:return
        try:box.set(",".join(map(str,crop_from_display(drag.pop("start"),(e.x,e.y),(0,0),scale,atlas.size))))
        except ValueError as err:status.set(str(err))
    canvas.bind("<ButtonPress-1>",start);canvas.bind("<B1-Motion>",move);canvas.bind("<ButtonRelease-1>",end)
    def show(*_):
        with Image.open(paths[choice.current()]) as im:
            im=im.resize((im.width*3,im.height*3),Image.Resampling.NEAREST);preview.photo=ImageTk.PhotoImage(checker(im,(220,220)));preview.configure(image=preview.photo)
        status.set("\n".join(app.registry.report(sheet_id)[:6]) or "QC cơ bản đạt")
    def apply():
        try:
            coords=tuple(map(int,box.get().split(","))) if box.get().strip() else None
            app.registry.edit_cell(sheet_id,choice.current(),coords,bg.get(),int(colors.get()),trim.get(),load_palette(app.registry.root) if use_palette.get() else None);show()
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    def undo():
        try:app.registry.undo_cell(sheet_id,choice.current());show()
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    choice.bind("<<ComboboxSelected>>",lambda e:(box.set(""),canvas.delete("selection"),show()))
    ttk.Button(right,text="Áp dụng từ atlas gốc",command=apply,style="Primary.TButton").pack(fill="x")
    ttk.Button(right,text="Hoàn tác / làm lại",command=undo).pack(fill="x",pady=5)
    show()
