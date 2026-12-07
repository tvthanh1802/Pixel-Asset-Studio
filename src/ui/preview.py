"""Interactive standalone preview; no game files are modified."""
import json
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from pathlib import Path
from PIL import Image,ImageTk
from src.godot.preview import Sandbox,load_sheet

def preview_window(app):
    reg=app.registry
    tiles=[];chars=[]
    for r in reg.rows():
        _,s=reg.get(r["id"])
        if r["status"] not in ("review","approved","exported"):continue
        if s.get("category")=="tileset" and (s["width"],s["height"])==(16,16):tiles.append(r["id"])
        if s.get("category")=="animation" and (s["width"],s["height"])==(16,32):chars.append(r["id"])
    if not tiles or not chars:raise ValueError("Cần tileset 16×16 và animation 16×32 có 4 hướng đã nhập ảnh")
    win=tk.Toplevel(app.root);win.title("Game Preview V2000");win.geometry("980x680");win.transient(app.root);win.grab_set()
    body=ttk.Frame(win,padding=12);body.pack(fill="both",expand=True)
    ttk.Label(body,text="Game Preview · PixelFantasy",style="Title.TLabel").pack(anchor="w")
    bar=ttk.Frame(body);bar.pack(fill="x",pady=8)
    tc=ttk.Combobox(bar,values=tiles,state="readonly",width=28);tc.pack(side="left");tc.current(0)
    ac=ttk.Combobox(bar,values=chars,state="readonly",width=28);ac.pack(side="left",padx=6);ac.current(0)
    left=ttk.Frame(body);left.pack(side="left",fill="both",expand=True)
    canvas=tk.Canvas(left,width=576,height=576,bg="#273831",highlightthickness=0,takefocus=True);canvas.pack()
    right=ttk.Frame(body,padding=8);right.pack(side="right",fill="y")
    brush=ttk.Combobox(right,state="readonly",width=32);brush.pack(fill="x")
    collision=tk.BooleanVar(value=True);status=tk.StringVar();ttk.Label(right,textvariable=status,wraplength=245).pack(pady=8)
    state={};held={};last_move=[0]
    def render():
        box=state["box"];im=box.draw(collision.get())
        canvas.photo=ImageTk.PhotoImage(im.resize((576,576),Image.Resampling.NEAREST))
        canvas.delete("all");canvas.create_image(0,0,image=canvas.photo,anchor="nw")
        status.set(f"Vị trí: {box.position} · {box.direction} · frame {box.frame+1}")
    def reset():
        if app.registry is not reg:raise ValueError("Dự án đã đổi")
        t,images=load_sheet(reg,tc.get(),"tileset",(16,16));a,frames=load_sheet(reg,ac.get(),"animation",(16,32))
        box=Sandbox(images,t.get("collision",[]),frames,a)
        state.update(box=box,tiles=tc.get(),character=ac.get())
        brush.configure(values=[f"{i}: {c['name']}" for i,c in enumerate(t["cells"])]);brush.current(0)
        held.clear();render();canvas.focus_set()
    def paint(e):
        if 0<=e.x<576 and 0<=e.y<576:
            state["box"].paint(e.x//48,e.y//48,brush.current());render()
        canvas.focus_set()
    def key(e,d):
        held[d]=True;return "break"
    def release(e,d):
        held.pop(d,None);return "break"
    def loop():
        if not win.winfo_exists():return
        if held:
            direction=next(reversed(held));last_move[0]+=50
            if last_move[0]>=150:
                state["box"].move(direction);last_move[0]=0
        else:last_move[0]=150
        state["box"].tick(50,bool(held));render()
        win.after(50,loop)
    def save():
        p=filedialog.asksaveasfilename(parent=win,defaultextension=".json")
        if p:
            box=state["box"]
            with Path(p).open("x",encoding="utf-8") as f:json.dump({"schema":1,"tiles":state["tiles"],"character":state["character"],"layout":box.layout,"position":box.position},f,indent=2)
    def load():
        p=filedialog.askopenfilename(parent=win,filetypes=[("JSON","*.json")])
        if not p:return
        with Path(p).open("rb") as f:raw=f.read(1024*1024+1)
        if len(raw)>1024*1024:raise ValueError("Layout too large")
        data=json.loads(raw)
        if data.get("schema")!=1 or data.get("tiles")!=state["tiles"] or data.get("character")!=state["character"]:raise ValueError("Select the same sheets before loading")
        state["box"].load_layout(data["layout"],data["position"]);render()
    def screenshot():
        p=filedialog.asksaveasfilename(parent=win,defaultextension=".png")
        if p:
            with Path(p).open("xb") as f:state["box"].draw(False).save(f,format="PNG")
    def guard(fn):
        try:fn()
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    ttk.Button(bar,text="Áp dụng sheet",command=lambda:guard(reset)).pack(side="left")
    ttk.Checkbutton(right,text="Hiện collision",variable=collision,command=render).pack(anchor="w")
    for label,fn in (("Lưu map JSON",save),("Mở map JSON",load),("Xuất ảnh PNG",screenshot)):
        ttk.Button(right,text=label,command=lambda fn=fn:guard(fn)).pack(fill="x",pady=4)
    ttk.Label(right,text="Click để tô tile. WASD / phím mũi tên để di chuyển. Đây là preview offline, không phải runtime Godot.",wraplength=245).pack(pady=8)
    canvas.bind("<Button-1>",lambda e:guard(lambda:paint(e)))
    canvas.bind("<FocusOut>",lambda e:held.clear())
    for k,d in (("w","up"),("a","left"),("s","down"),("d","right"),("Up","up"),("Left","left"),("Down","down"),("Right","right")):
        canvas.bind("<KeyPress-"+k+">",lambda e,d=d:key(e,d));canvas.bind("<KeyRelease-"+k+">",lambda e,d=d:release(e,d))
    try:reset()
    except Exception:win.destroy();raise
    loop()
