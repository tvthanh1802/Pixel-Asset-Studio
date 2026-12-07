import tkinter as tk
from tkinter import ttk,messagebox, filedialog
from PIL import Image,ImageTk
from src.ai.provider_assets import normalize,provider_prompt,revision_family,near_duplicates,readiness
from src.processing.downloads import save_pixels
from src.processing.image_tools import load_palette
from src.ui.visual import checker
from pathlib import Path
import json

def normalize_window(app,sheet):
    row,spec=app.registry.get(sheet)
    if row["status"]!="review":raise ValueError("Chọn sheet review")
    win=tk.Toplevel(app.root);win.title("Smart Sprite Normalizer");win.geometry("820x590");win.transient(app.root);win.grab_set()
    choice=ttk.Combobox(win,state="readonly",values=[f"{i+1}: {c['name']}" for i,c in enumerate(spec["cells"])]);choice.pack(fill="x",padx=12,pady=8);choice.current(0)
    bar=ttk.Frame(win);bar.pack(fill="x",padx=12)
    remove=tk.BooleanVar();trim=tk.BooleanVar();palette=tk.BooleanVar();tolerance=tk.IntVar(value=12);alpha=tk.IntVar(value=0)
    for label,var in [("Xóa nền viền",remove),("Cắt lề alpha",trim),("Áp palette",palette)]:ttk.Checkbutton(bar,text=label,variable=var).pack(side="left")
    ttk.Label(bar,text="Ngưỡng nền").pack(side="left");ttk.Spinbox(bar,from_=0,to=80,textvariable=tolerance,width=4).pack(side="left")
    ttk.Label(bar,text="Ngưỡng alpha").pack(side="left");ttk.Spinbox(bar,from_=0,to=254,textvariable=alpha,width=4).pack(side="left")
    panel=ttk.Frame(win);panel.pack(fill="both",expand=True)
    left=ttk.Label(panel);right=ttk.Label(panel);left.pack(side="left",expand=True);right.pack(side="right",expand=True)
    state={}
    def preview():
        try:
            with Image.open(app.registry.cells(sheet)[choice.current()]) as im:im=im.convert("RGBA")
            out=normalize(im,(spec["width"],spec["height"]),remove.get(),tolerance.get(),alpha.get(),trim.get(),load_palette(app.registry.root) if palette.get() else None)
            state.update(im=out,index=choice.current())
            for label,src in [(left,im),(right,out)]:
                src=src.resize((src.width*4,src.height*4),Image.Resampling.NEAREST);label.photo=ImageTk.PhotoImage(checker(src,(300,300)));label.configure(image=label.photo)
        except Exception as e:state.clear();messagebox.showerror("Lỗi",str(e),parent=win)
    def save():
        if not state or state["index"]!=choice.current():return
        try:save_pixels(app.registry,sheet,state["index"],state["im"]);messagebox.showinfo("Đã lưu","Có thể undo trong Smart Slicer.",parent=win)
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    ttk.Label(win,text="Trái: hiện tại · Phải: kết quả thử. Xóa nền viền chỉ phù hợp nền đơn sắc.").pack()
    ttk.Button(win,text="Xem thử",command=preview).pack(pady=4);ttk.Button(win,text="Lưu kết quả đang xem",command=save).pack(pady=4)
    choice.bind("<<ComboboxSelected>>",lambda _:preview());preview()

def compare_window(app,sheet):
    family=revision_family(app.registry,sheet)
    win=tk.Toplevel(app.root);win.title("Revision Compare");win.geometry("900x550");win.transient(app.root);win.grab_set()
    ids=[r["id"] for r in family];bar=ttk.Frame(win);bar.pack(fill="x",pady=8)
    panel=ttk.Frame(win);panel.pack(fill="both",expand=True)
    combos=[];labels=[]
    for col in range(2):
        c=ttk.Combobox(bar,values=ids,state="readonly",width=40);c.pack(side="left",expand=True);c.current(0 if col==0 else len(ids)-1);combos.append(c)
        l=ttk.Label(panel);l.pack(side="left",expand=True);labels.append(l)
    def render(*_):
        for c,l in zip(combos,labels):
            path=app.registry.root/"review"/c.get()/"atlas.png"
            if not path.exists():l.configure(image="",text="Chưa có ảnh");continue
            with Image.open(path) as im:l.photo=ImageTk.PhotoImage(checker(im,(380,380)))
            l.configure(image=l.photo,text="")
    for c in combos:c.bind("<<ComboboxSelected>>",render)
    render()

def export_report(app,kind):
    if kind=="near":data=near_duplicates(app.registry);message=f"{len(data['matches'])} cặp gần giống; chỉ tham khảo"
    else:
        p=app.choose_game()
        if not p:return
        data=readiness(app.registry,p);message=f"{data['ready']}/{data['total']} sheet đạt kiểm tra PNG và metadata"
    messagebox.showinfo("Báo cáo",message)
    dest=filedialog.asksaveasfilename(defaultextension=".json")
    if dest:Path(dest).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
