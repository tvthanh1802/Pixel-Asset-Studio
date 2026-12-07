import tkinter as tk
from tkinter import ttk,filedialog,messagebox,simpledialog
from pathlib import Path
import json
from src.processing.design_tools import design_plan,dependency_report,texture_atlas,composite_map
from PIL import Image,ImageTk

def design_window(app):
    win=tk.Toplevel(app.root);win.title("Game Design → Asset Plan");win.geometry("850x600");win.transient(app.root);win.grab_set()
    ttk.Label(win,text="ASSET | pack | type | subject | style").pack(pady=8)
    text=tk.Text(win,wrap="word");text.pack(fill="both",expand=True,padx=12)
    text.insert("1.0","- ASSET | greenhaven | building | forge | bright_cozy\n- ASSET | mistwood | creature | crystal beetle | mistwood\n")
    def load():
        p=filedialog.askopenfilename(parent=win,filetypes=[("Text / Markdown","*.md *.txt")])
        if p:text.delete("1.0","end");text.insert("1.0",Path(p).read_text(encoding="utf-8"))
    def plan():
        try:
            result=design_plan(text.get("1.0","end"),app.registry.root)
            if messagebox.askyesno("Kế hoạch",f"{len(result)} sheet · {sum(len(s['cells']) for s in result)} ô. Chưa tạo ảnh. Nhập?",parent=win):
                app.registry.load_plan(result);app.refresh();win.destroy()
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    ttk.Button(win,text="Mở tài liệu Markdown",command=load).pack(pady=5)
    ttk.Button(win,text="Lập kế hoạch",command=plan,style="Primary.TButton").pack(pady=5)

def dependency_window(app):
    p=app.choose_game()
    if not p:return
    report=dependency_report(app.registry,p)
    win=tk.Toplevel(app.root);win.title("Asset Dependencies · Godot");win.geometry("1050x650");win.transient(app.root);win.grab_set()
    ttk.Label(win,text=f"{len(report['references'])} tham chiếu · {report['missing']} thiếu · {report['unplanned_missing']} thiếu chưa có kế hoạch",style="Title.TLabel").pack(pady=12)
    only=tk.BooleanVar(value=True);tree=ttk.Treeview(win,columns=("state","sheet","users"),show="tree headings")
    tree.heading("#0",text="Resource path");tree.column("#0",width=400)
    for k in ("state","sheet","users"):tree.heading(k,text=k);tree.column(k,width=180)
    tree.pack(fill="both",expand=True,padx=12)
    def refresh():
        tree.delete(*tree.get_children())
        for r in report["references"]:
            if only.get() and r["status"]=="present":continue
            tree.insert("","end",text=r["path"],values=(r["status"],r["sheet"] or "—",", ".join(r["referenced_by"])))
    def export():
        p=filedialog.asksaveasfilename(parent=win,defaultextension=".json")
        if p:Path(p).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    ttk.Checkbutton(win,text="Chỉ hiển thị thiếu / không an toàn",variable=only,command=refresh).pack()
    ttk.Button(win,text="Xuất báo cáo JSON",command=export).pack(pady=8);refresh()

def atlas_dialog(app):
    size=simpledialog.askinteger("Texture Atlas","Kích thước trang: 256, 512, 1024, 2048, 4096",initialvalue=1024,parent=app.root)
    if size is None:return
    pack=simpledialog.askstring("Texture Atlas","Pack ID (trống = tất cả đã duyệt)",parent=app.root)
    if pack is None:return
    p=filedialog.asksaveasfilename(parent=app.root,defaultextension=".zip",filetypes=[("ZIP","*.zip")])
    if p:
        godot=messagebox.askyesno("Atlas","Đóng gói kèm AtlasTexture .tres cho Godot?",parent=app.root)
        report=texture_atlas(app.registry,p,pack.strip() or None,size,godot=godot);messagebox.showinfo("Atlas",f"{report['pages']} trang · {len(report['sprites'])} sprite")

def map_composer(app):
    """Read-only preview using sprites already in workspace."""
    approved=[r["id"] for r in app.registry.rows() if r["status"] in ("review","approved","exported")]
    if not approved:raise ValueError("Cần sheet có ảnh")
    win=tk.Toplevel(app.root);win.title("Multi-tileset Map Composer");win.geometry("1000x700");win.transient(app.root);win.grab_set()
    left=ttk.Frame(win,padding=10);left.pack(side="left",fill="both",expand=True)
    right=ttk.Frame(win,padding=10);right.pack(side="right",fill="y")
    canvas=tk.Canvas(left,width=512,height=512,bg="#e7ece4");canvas.pack()
    sheet=ttk.Combobox(right,values=approved,width=35);sheet.pack();sheet.set(approved[0])
    choice=ttk.Combobox(right,state="readonly",width=35);choice.pack()
    tiles=[];objects=[];layout=[[0]*8 for _ in range(8)];placed={};mode=tk.StringVar(value="tile");brush=None
    note=tk.StringVar(value="Thêm tile đầu tiên để bắt đầu");ttk.Label(left,textvariable=note).pack()
    def choices(*_):
        try:
            _,s=app.registry.get(sheet.get());choice.configure(values=[f"{i+1}: {c['name']}" for i,c in enumerate(s["cells"])]);choice.current(0)
        except Exception:choice.configure(values=[]);choice.set("")
    def render():
        canvas.delete("all")
        if not tiles:return
        ordered=sorted(placed.items(),key=lambda kv:(kv[0][1],kv[0][0]))
        im=composite_map([x[1] for x in tiles],layout,[(x,y,objects[i][1]) for (x,y),i in ordered])
        canvas.photo=ImageTk.PhotoImage(im.resize((512,512),Image.Resampling.NEAREST));canvas.create_image(0,0,anchor="nw",image=canvas.photo);note.set(f"{len(tiles)} tile · {len(placed)} vật thể")
    def add():
        nonlocal brush
        try:
            _,s=app.registry.get(sheet.get());i=choice.current()
            if i<0:raise ValueError("Chọn ô")
            with Image.open(app.registry.cells(sheet.get())[i]) as src:im=src.convert("RGBA")
            target=tiles if mode.get()=="tile" else objects
            if mode.get()=="tile" and tiles and tiles[0][1].size!=im.size:raise ValueError("Tile phải cùng kích thước")
            if mode.get()=="tile" and (im.width!=im.height or im.width>64):raise ValueError("Chọn tile vuông tối đa 64px")
            target.append((s["cells"][i]["path"],im));brush=(mode.get(),len(target)-1);render()
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    def paint(e):
        if not tiles or not brush or not (0<=e.x<512 and 0<=e.y<512):return
        x,y=e.x//64,e.y//64
        if brush[0]=="tile":layout[y][x]=brush[1]
        else:placed[(x,y)]=brush[1]
        render()
    def remove(e):
        placed.pop((e.x//64,e.y//64),None);render()
    def save_map():
        if not tiles:return
        try:
            from src.processing.map_tools import map_document
            from src.core.game_data import atomic_json
            p=filedialog.asksaveasfilename(parent=win,defaultextension=".json")
            if p:atomic_json(Path(p),map_document(tiles,layout,objects,placed))
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    def load_map():
        nonlocal brush
        try:
            from src.processing.map_tools import load_map_assets
            p=filedialog.askopenfilename(parent=win,filetypes=[("Map JSON","*.json")])
            if not p:return
            t,o,l,m=load_map_assets(app.registry,json.loads(Path(p).read_text(encoding="utf-8")))
            if len(l)!=8 or len(l[0])!=8:raise ValueError("Composer supports 8×8 only")
            tiles[:]=t;objects[:]=o;layout[:]=l;placed.clear();placed.update(m);brush=("tile",0);render()
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    def save():
        if not tiles:return
        p=filedialog.asksaveasfilename(parent=win,defaultextension=".png")
        if p:
            im=composite_map([x[1] for x in tiles],layout,[(x,y,objects[i][1]) for (x,y),i in sorted(placed.items(),key=lambda kv:(kv[0][1],kv[0][0]))]);im.save(p,format="PNG")
    sheet.bind("<<ComboboxSelected>>",choices);sheet.bind("<Return>",choices);choices()
    ttk.Radiobutton(right,text="Tile nền",variable=mode,value="tile").pack(anchor="w")
    ttk.Radiobutton(right,text="Nhân vật / công trình",variable=mode,value="object").pack(anchor="w")
    ttk.Button(right,text="Thêm asset làm bút",command=add).pack(fill="x",pady=8)
    ttk.Label(right,text="Click trái để đặt asset. Click phải xóa vật thể. Chọn tile cùng kích thước. Đây là preview, không tạo scene.",wraplength=270).pack()
    ttk.Button(right,text="Lưu map JSON",command=save_map).pack(fill="x",pady=4)
    ttk.Button(right,text="Mở map JSON",command=load_map).pack(fill="x",pady=4)
    ttk.Button(right,text="Xuất ảnh preview",command=save).pack(fill="x",pady=8)
    canvas.bind("<Button-1>",paint);canvas.bind("<Button-3>",remove)
