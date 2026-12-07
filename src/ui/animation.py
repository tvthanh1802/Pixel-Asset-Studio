import tkinter as tk
from tkinter import ttk,messagebox,filedialog
from PIL import Image,ImageTk
from src.processing.animation import tracks,set_timing,export_gif
from src.ui.visual import checker

def animation_window(app,sid):
    row,s=app.registry.get(sid);groups=tracks(s)
    if row["status"]=="pending":raise ValueError("Chưa có ảnh")
    cache=[]
    for p in app.registry.cells(sid):
        with Image.open(p) as im:cache.append(im.convert("RGBA"))
    win=tk.Toplevel(app.root);win.title("Animation Timing Studio");win.geometry("820x680");win.transient(app.root);win.grab_set()
    direction=ttk.Combobox(win,values=list(groups),state="readonly");direction.pack(pady=8);direction.current(0)
    fps=tk.IntVar(value=s.get("fps",8));ttk.Label(win,text="FPS cơ sở (1–30)").pack();ttk.Spinbox(win,from_=1,to=30,textvariable=fps,width=6).pack()
    image=ttk.Label(win);image.pack(expand=True)
    durations=[tk.StringVar(value=str(c.get("duration",1.0))) for c in s["cells"]]
    strip=ttk.Frame(win);strip.pack(fill="x",padx=10)
    playing=tk.BooleanVar(value=True);ttk.Checkbutton(win,text="Phát",variable=playing).pack()
    pos=0;timer=None
    def group():return groups[direction.get()]
    def timing():
        rate=fps.get()
        if not 1<=rate<=30:raise ValueError("FPS 1–30")
        vals=[float(v.get()) for v in durations]
        if any(not .25<=d<=8 for d in vals):raise ValueError("Duration 0.25–8")
        return rate,vals
    def redraw(*_):
        nonlocal pos
        pos=0
        for child in strip.winfo_children():child.destroy()
        for n,i,_ in group():
            cell=ttk.Frame(strip);cell.pack(side="left",expand=True);ttk.Label(cell,text=f"Frame {n+1}").pack();ttk.Entry(cell,textvariable=durations[i],width=6).pack()
    def tick():
        nonlocal pos,timer
        delay=125
        try:
            rate,vals=timing();_,i,_=group()[pos%len(group())];im=cache[i];im=im.resize((im.width*4,im.height*4),Image.Resampling.NEAREST)
            image.photo=ImageTk.PhotoImage(checker(im,(280,280)));image.configure(image=image.photo)
            delay=max(1,round(1000*vals[i]/rate))
            if playing.get():pos+=1
        except (ValueError,tk.TclError):pass
        timer=win.after(delay,tick)
    def save():
        try:rate,vals=timing();set_timing(app.registry,sid,rate,vals);app.refresh();messagebox.showinfo("Đã lưu","Timing đã lưu.",parent=win)
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    def gif():
        try:
            rate,vals=timing();indices=[i for _,i,_ in group()]
            p=filedialog.asksaveasfilename(parent=win,defaultextension=".gif")
            if p:export_gif([cache[i] for i in indices],[max(10,round(1000*vals[i]/rate)) for i in indices],p)
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    def close():
        if timer:win.after_cancel(timer)
        win.destroy()
    ttk.Label(win,text="Duration: hệ số thời lượng frame, 1.0 = tốc độ cơ sở").pack()
    ttk.Button(win,text="Lưu timing",command=save,state="normal" if row["status"]=="review" else "disabled").pack(pady=4)
    ttk.Button(win,text="Xuất GIF hướng đang xem",command=gif).pack(pady=4)
    direction.bind("<<ComboboxSelected>>",redraw);win.protocol("WM_DELETE_WINDOW",close);redraw();tick()
