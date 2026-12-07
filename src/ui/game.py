import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from PIL import Image,ImageTk
from src.core.game_data import auto_layout,item_db,save_item,atomic_json
from src.godot.world import tile_preview

def map_window(app,sheet):
    row,spec=app.registry.get(sheet)
    if spec.get("category")!="tileset":raise ValueError("Chọn tileset đã có ảnh")
    images=[]
    for p in app.registry.cells(sheet):
        with Image.open(p) as im:images.append(im.convert("RGBA"))
    win=tk.Toplevel(app.root);win.title("World Studio · Auto Tileset / Collision");win.geometry("950x730")
    win.transient(app.root);win.grab_set()
    layout=[[0]*8 for _ in range(8)];blocked=set(spec.get("collision",[]))
    left=ttk.Frame(win,padding=12);left.pack(side="left",fill="both",expand=True)
    right=ttk.Frame(win,padding=12);right.pack(side="right",fill="y")
    canvas=tk.Canvas(left,width=512,height=512,highlightthickness=0);canvas.pack()
    info=tk.StringVar();ttk.Label(left,textvariable=info).pack()
    choice=ttk.Combobox(right,values=[f"{i}: {c['name']}" for i,c in enumerate(spec["cells"])],state="readonly",width=35);choice.pack();choice.current(0)
    overlay=tk.BooleanVar(value=True);player=tk.BooleanVar(value=False);position=[0,0]
    def refresh():
        im,warnings=tile_preview(images,layout)
        canvas.photo=ImageTk.PhotoImage(im.resize((512,512),Image.Resampling.NEAREST));canvas.delete("all");canvas.create_image(0,0,anchor="nw",image=canvas.photo)
        if overlay.get():
            for y,r in enumerate(layout):
                for x,i in enumerate(r):
                    if i in blocked:canvas.create_rectangle(x*64,y*64,(x+1)*64,(y+1)*64,outline="#ff7043",width=3)
        if player.get():
            if layout[position[1]][position[0]] in blocked:
                free=next(((x,y) for y,r in enumerate(layout) for x,i in enumerate(r) if i not in blocked),None)
                if free is None:player.set(False)
                else:position[:]=free
        if player.get():
            x,y=position;canvas.create_oval(x*64+18,y*64+18,x*64+46,y*64+46,fill="#f4d99c",outline="#233b31",width=2)
        info.set(f"{len(warnings)} cạnh khác pixel · {len(blocked)} loại tile chặn")
    def click(e):
        if 0<=e.x<512 and 0<=e.y<512:layout[e.y//64][e.x//64]=choice.current();refresh()
    def auto():
        try:layout[:]=auto_layout(images,seed=choice.current());refresh()
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    def toggle():
        i=choice.current()
        if i in blocked:blocked.remove(i)
        else:blocked.add(i)
        refresh()
    def save_collision():
        try:app.registry.collision_settings(sheet,list(blocked));app.refresh();info.set("Đã lưu collision cho lần xuất Godot")
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    def walk(dx,dy):
        if not player.get():return
        x,y=position[0]+dx,position[1]+dy
        if 0<=x<8 and 0<=y<8 and layout[y][x] not in blocked:position[:]=[x,y];refresh()
    def export():
        p=filedialog.asksaveasfilename(parent=win,defaultextension=".json")
        if p:
            from pathlib import Path
            atomic_json(Path(p),{"sheet_id":sheet,"tile_size":[spec["width"],spec["height"]],"layout":layout,"collision":sorted(blocked),"sources":[c["path"] for c in spec["cells"]]})
    ttk.Button(right,text="Auto ghép cạnh",command=auto).pack(fill="x",pady=5)
    ttk.Button(right,text="Bật/tắt collision tile đang chọn",command=toggle).pack(fill="x",pady=5)
    ttk.Button(right,text="Lưu collision",command=save_collision,state="normal" if row["status"]=="review" else "disabled").pack(fill="x",pady=5)
    ttk.Checkbutton(right,text="Hiện collision",variable=overlay,command=refresh).pack(anchor="w")
    ttk.Checkbutton(right,text="Preview di chuyển (phím mũi tên)",variable=player,command=refresh).pack(anchor="w")
    ttk.Button(right,text="Xuất map JSON",command=export).pack(fill="x",pady=5)
    ttk.Label(right,text="Ghép cạnh theo màu pixel, không tự hiểu địa hình. Collision là ô vuông đầy đủ.",wraplength=285).pack(pady=10)
    canvas.bind("<Button-1>",click)
    for key,dx,dy in [("Left",-1,0),("Right",1,0),("Up",0,-1),("Down",0,1)]:win.bind("<"+key+">",lambda e,dx=dx,dy=dy:walk(dx,dy))
    refresh()

def items_window(app):
    win=tk.Toplevel(app.root);win.title("Item Database");win.geometry("850x550");win.transient(app.root);win.grab_set()
    left=ttk.Frame(win,padding=10);left.pack(side="left",fill="both",expand=True)
    right=ttk.Frame(win,padding=10);right.pack(side="right",fill="y")
    lst=tk.Listbox(left);lst.pack(fill="both",expand=True)
    vars={k:tk.StringVar() for k in ("id","name","category","rarity","price","icon")}
    vars["category"].set("material");vars["rarity"].set("common");vars["price"].set("0")
    for k,v in vars.items():
        ttk.Label(right,text=k).pack(anchor="w")
        options={"category":("material","food","tool","equipment","seed","quest","other"),"rarity":("common","uncommon","rare","epic","legendary")}
        if k in options:ttk.Combobox(right,textvariable=v,values=options[k],state="readonly").pack(fill="x")
        else:ttk.Entry(right,textvariable=v,width=44).pack(fill="x")
    def refresh():
        lst.delete(0,"end")
        for k in sorted(item_db(app.registry.root)):lst.insert("end",k)
    def select(_):
        if lst.curselection():
            item=item_db(app.registry.root)[lst.get(lst.curselection()[0])]
            for k,v in vars.items():v.set(item[k])
    def icon():
        try:
            _,spec=app.registry.get(app.selected())
            from tkinter import simpledialog
            i=simpledialog.askinteger("Icon","Số ô (1 trở lên)",minvalue=1,maxvalue=len(spec["cells"]),parent=win)
            if i:vars["icon"].set(spec["cells"][i-1]["path"])
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    def save():
        try:
            item={k:v.get() for k,v in vars.items()};item["price"]=int(item["price"])
            if item["id"] in item_db(app.registry.root) and not messagebox.askyesno("Cập nhật","Ghi đè thông tin item này?",parent=win):return
            save_item(app.registry.root,item);refresh()
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    def export():
        p=filedialog.asksaveasfilename(parent=win,defaultextension=".json")
        if p:
            from pathlib import Path
            atomic_json(Path(p),list(item_db(app.registry.root).values()))
    lst.bind("<<ListboxSelect>>",select)
    ttk.Button(right,text="Lấy icon từ atlas đang chọn",command=icon).pack(fill="x",pady=5)
    ttk.Button(right,text="Lưu item",command=save).pack(fill="x",pady=5)
    ttk.Button(right,text="Xuất JSON",command=export).pack(fill="x",pady=5)
    refresh()
