"""VFX workbench: compare real renders, ask AI for validated art direction, export."""
import os
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from pathlib import Path
from PIL import Image, ImageTk
from src.vfx.studio import catalog,defaults,PRESETS,settings,render,ai_request,export,render_pack
from src.ai.prompt_director import ROUTER_MODELS
from src.core.game_data import atomic_json
from src.ui.visual import checker

def vfx_window(app):
    win=tk.Toplevel(app.root);win.title("VFX Studio · Bright Cozy");win.geometry("1190x760");win.minsize(950,650)
    win.transient(app.root);win.grab_set()
    body=ttk.Frame(win,padding=12);body.pack(fill="both",expand=True)
    header=ttk.Frame(body,style="Panel.TFrame",padding=12);header.pack(fill="x")
    ttk.Label(header,text="VFX Studio",style="Title.TLabel").pack(anchor="w")
    ttk.Label(header,text="Pixelfx  ·  Render procedural  ·  So sánh bản gốc / bản tinh chỉnh  ·  Xuất Godot",style="Muted.TLabel").pack(anchor="w")
    cfgpath=app.registry.root/"vfx-settings.json"
    saved={}
    try:
        import json
        saved=json.loads(cfgpath.read_text(encoding="utf-8"))
        if not isinstance(saved,dict):saved={}
    except (OSError,ValueError):pass
    default_repo=app.base/"pixelfx"
    repo=tk.StringVar(value=str(saved.get("repo",default_repo)))
    source=ttk.Frame(body);source.pack(fill="x",pady=8)
    ttk.Label(source,text="Thư mục Pixelfx").pack(side="left")
    ttk.Entry(source,textvariable=repo).pack(side="left",fill="x",expand=True,padx=8)
    state={"ids":[],"original":None,"variant":None,"busy":False,"tick":0,"timer":None}
    status=tk.StringVar(value="Chọn thư mục Pixelfx đã cài (INSTALL_PIXELFX.cmd hoặc clone chính chủ).")
    main=ttk.Panedwindow(body,orient="horizontal");main.pack(fill="both",expand=True)
    left=ttk.Frame(main,style="Panel.TFrame",padding=10);right=ttk.Frame(main,style="Panel.TFrame",padding=10)
    main.add(left,weight=1);main.add(right,weight=3)
    ttk.Label(left,text="Thư viện hiệu ứng",style="Title.TLabel").pack(anchor="w")
    query=tk.StringVar()
    ttk.Entry(left,textvariable=query).pack(fill="x",pady=6)
    items=tk.Listbox(left,exportselection=False,height=18,relief="flat",background="#f4f7fa",foreground="#172e3c",selectbackground="#137c72",selectforeground="white")
    items.pack(fill="both",expand=True)
    count=tk.StringVar();ttk.Label(left,textvariable=count,style="Muted.TLabel").pack(anchor="w",pady=4)
    def filter_items(*_):
        items.delete(0,"end")
        match=[i for i in state["ids"] if query.get().strip().lower() in i]
        for i in match:items.insert("end",i)
        count.set(f"{len(match)} / {len(state['ids'])} hiệu ứng")
        if match:items.selection_set(0)
    query.trace_add("write",filter_items)
    def load():
        if state["busy"]:return
        try:
            state["ids"]=catalog(repo.get());filter_items()
            atomic_json(cfgpath,{"repo":repo.get()})
            status.set(f"Đã đọc {len(state['ids'])} hiệu ứng. Chọn một hiệu ứng và render.")
        except Exception as e:status.set(str(e))
    def browse():
        if state["busy"]:return
        p=filedialog.askdirectory(parent=win)
        if p:repo.set(p);load()
    ttk.Button(source,text="Chọn",command=browse).pack(side="right")
    ttk.Button(source,text="Đọc thư viện",command=load).pack(side="right",padx=4)
    controls=ttk.Frame(right,style="Panel.TFrame");controls.pack(fill="x")
    preset=tk.StringVar(value="Harvest Ember")
    raw=defaults(preset.get())
    values={k:tk.StringVar(value=",".join(v) if k=="palette" else str(v.get("height","")) if k=="shape" else str(v)) for k,v in raw.items()}
    ttk.Label(controls,text="Preset",style="Panel.TLabel").grid(row=0,column=0,sticky="w")
    select=ttk.Combobox(controls,textvariable=preset,values=list(PRESETS),state="readonly",width=21);select.grid(row=0,column=1,columnspan=2,sticky="ew")
    def fill(cfg):
        for k,v in cfg.items():values[k].set(",".join(v) if k=="palette" else str(v.get("height","")) if k=="shape" else str(v))
    select.bind("<<ComboboxSelected>>",lambda e:fill(defaults(preset.get())))
    ttk.Label(controls,text="Palette",style="Panel.TLabel").grid(row=1,column=0,sticky="w",pady=5)
    ttk.Entry(controls,textvariable=values["palette"]).grid(row=1,column=1,columnspan=5,sticky="ew")
    for n,(k,label) in enumerate((("fps","FPS"),("seed","Seed"),("light","Glow"),("scale","Scale %"),("speed","Speed"))):
        row=2+n//3;col=(n%3)*2
        ttk.Label(controls,text=label,style="Panel.TLabel").grid(row=row,column=col,sticky="w",pady=3)
        ttk.Entry(controls,textvariable=values[k],width=9).grid(row=row,column=col+1,sticky="ew",padx=(3,9))
    ttk.Label(controls,text="Campfire height",style="Panel.TLabel").grid(row=3,column=4,sticky="w")
    ttk.Entry(controls,textvariable=values["shape"],width=9).grid(row=3,column=5,sticky="ew",padx=(3,9))
    for col in (1,3,5):controls.columnconfigure(col,weight=1)
    def config():
        return settings(dict(palette=[v.strip() for v in values["palette"].get().split(",") if v.strip()],
                             fps=int(values["fps"].get()),seed=int(values["seed"].get()),light=float(values["light"].get()),
                             scale=int(values["scale"].get()),speed=float(values["speed"].get()),shape={"height":int(values["shape"].get())} if values["shape"].get().strip() else {}))
    def selected():
        if not items.curselection():raise ValueError("Chọn hiệu ứng")
        return items.get(items.curselection()[0])
    previews=ttk.Frame(right,style="Panel.TFrame");previews.pack(fill="both",expand=True,pady=8)
    panels={}
    for i,(key,title) in enumerate((("original","A · Pixelfx gốc"),("variant","B · Phiên bản game"))):
        previews.columnconfigure(i,weight=1);previews.rowconfigure(0,weight=1)
        card=ttk.Frame(previews,padding=8);card.grid(row=0,column=i,sticky="nsew",padx=4)
        ttk.Label(card,text=title,font=("Segoe UI",11,"bold")).pack(anchor="center")
        image=ttk.Label(card,text="Chưa render",anchor="center");image.pack(fill="both",expand=True)
        details=tk.StringVar();ttk.Label(card,textvariable=details,wraplength=310).pack(fill="x")
        panels[key]=(image,details)
    playing=tk.BooleanVar(value=True);ttk.Checkbutton(right,text="Phát animation",variable=playing).pack(anchor="w")
    note=tk.StringVar(value="AI chỉ đề xuất tham số đã kiểm tra; không thực thi code do AI viết.")
    ttk.Label(right,textvariable=note,wraplength=720).pack(fill="x",pady=3)
    buttonbar=ttk.Frame(right,style="Panel.TFrame");buttonbar.pack(fill="x",pady=4)
    actions=[]
    def task(label,fn,done):
        if state["busy"]:return
        state["busy"]=True
        for b in actions:b.configure(state="disabled")
        status.set(label)
        def worker():
            try:result=fn()
            except Exception as e:win.after(0,lambda e=str(e):finish(None,e))
            else:win.after(0,lambda:finish(result,None))
        def finish(result,error):
            state["busy"]=False
            for b in actions:b.configure(state="normal")
            if error:status.set(error)
            else:
                try:done(result)
                except Exception as e:status.set(str(e))
        threading.Thread(target=worker,daemon=True).start()
    def set_render(result):
        state.update(result);state["tick"]=0
        for key in ("original","variant"):
            if not state[key]:continue
            r=state[key];m=r["meta"];q=r["qc"]
            panels[key][1].set(f"{m['id']} · {m['w']}×{m['h']} px · {q['frames']} frame · {'Loop' if m['loop'] else 'One-shot'} · {'QC đạt' if q['passed'] else 'QC lỗi'}\n" + "\n".join(q["warnings"]))
        status.set("Render hoàn tất · xem A/B và kiểm tra trước khi xuất.")
    def compare():
        try:
            fx=selected();c=config();root=repo.get()
            base=dict(c,palette=[],light=1,scale=100,speed=1,shape={})
            task("Đang render A/B…",lambda:{"original":render(root,fx,base),"variant":render(root,fx,c)},set_render)
        except Exception as e:status.set(str(e))
    ai_provider=tk.StringVar(value="9Router");model=tk.StringVar(value=ROUTER_MODELS[0])
    ai=ttk.Frame(right,style="Panel.TFrame");ai.pack(fill="x",pady=4)
    ttk.Combobox(ai,textvariable=ai_provider,values=["9Router","Muse Chat"],state="readonly",width=12).pack(side="left")
    ttk.Combobox(ai,textvariable=model,values=ROUTER_MODELS,width=24).pack(side="left",padx=5)
    def ask_ai():
        r=state["variant"]
        if not r:status.set("Render trước khi AI đánh giá.");return
        brief=simpledialog.askstring("Art direction","Bối cảnh game và ý muốn tinh chỉnh:",initialvalue="PixelFantasy Bright Cozy: màu ấm, vừa tầm nhân vật 16×32, giữ silhouette dễ đọc.",parent=win)
        if not brief:return
        provider=ai_provider.get();m=model.get();key=os.environ.get("NINEROUTER_KEY" if provider=="9Router" else "MUSE_GATEWAY_KEY","")
        if not messagebox.askyesno("AI review","Gửi contact sheet và mô tả hiệu ứng sang provider đã chọn để nhận đề xuất?",parent=win):return
        def done(suggestion):
            cfg,reason=suggestion
            note.set("AI: "+reason)
            if messagebox.askyesno("Áp dụng đề xuất",reason+"\n\nÁp dụng vào ô thiết lập? Render A/B lại để so sánh.",parent=win):fill(cfg)
            status.set("Đã nhận đề xuất. Chưa thay đổi sprite đã render.")
        task("AI đang đánh giá…",lambda:ai_request(r,brief,key,provider,m),done)
    def save(godot):
        r=state["variant"]
        if not r:status.set("Render bản B trước.");return
        if not r["qc"]["passed"]:status.set("QC không đạt.");return
        name=simpledialog.askstring("Tên asset","Tên variant (chữ thường ASCII, số, _)",initialvalue=r["meta"]["id"].replace("/","_").replace("-","_")+"_cozy",parent=win)
        if not name:return
        folder=filedialog.askdirectory(parent=win,title="Chọn project Godot" if godot else "Chọn thư mục xuất")
        if not folder:return
        if not messagebox.askyesno("Xuất VFX","Xuất bản B đã render: "+r["meta"]["id"]+"?\n"+"\n".join(r["qc"]["warnings"]),parent=win):return
        task("Đang xuất…",lambda:export(r,folder,name,godot),lambda path:status.set("Đã xuất: "+str(path)))
    def pack():
        try:
            fx=selected();c=config();root=repo.get()
            prefix=simpledialog.askstring("Bộ palette","Prefix cho 5 biến thể",initialvalue=fx.replace("/","_").replace("-","_")[:45],parent=win)
            if not prefix:return
            dest=filedialog.askdirectory(parent=win,title="Thư mục review ứng viên")
            if not dest:return
            if not messagebox.askyesno("Tạo bộ preset","Render 4 palette Bright Cozy vào thư mục review? Không xuất trực tiếp vào game.",parent=win):return
            task("Đang tạo 4 ứng viên…",lambda:render_pack(root,fx,c,dest,prefix),lambda paths:status.set(f"Đã tạo {len(paths)} ứng viên PNG/JSON. Kiểm tra trước khi đưa vào game."))
        except Exception as e:status.set(str(e))
    for parent,label,fn in ((buttonbar,"Render A/B",compare),(ai,"AI cải tiến",ask_ai),(buttonbar,"Xuất Godot",lambda:save(True)),(buttonbar,"Xuất PNG + JSON",lambda:save(False)),(buttonbar,"Bộ 4 palette",pack)):
        b=ttk.Button(parent,text=label,command=fn,style="Primary.TButton" if label=="Render A/B" else "TButton");b.pack(side="left",padx=4);actions.append(b)
    ttk.Label(body,textvariable=status,wraplength=1100).pack(fill="x",pady=5)
    def tick():
        if playing.get():state["tick"]+=1
        for key,(widget,_) in panels.items():
            r=state[key]
            if not r:continue
            m=r["meta"];fps=m["config"]["fps"]*m["config"]["speed"]
            i=int(state["tick"]*fps/20)%len(r["frames"]);im=r["frames"][i]
            factor=min(4, max(1,min(280//im.width,210//im.height)))
            im=im.resize((im.width*factor,im.height*factor),Image.Resampling.NEAREST)
            widget.photo=ImageTk.PhotoImage(checker(im,(290,220)));widget.configure(image=widget.photo,text="")
        state["timer"]=win.after(50,tick)
    def close():
        if state["busy"]:messagebox.showinfo("VFX Studio","Chờ tác vụ hiện tại kết thúc.",parent=win);return
        if state["timer"]:win.after_cancel(state["timer"])
        win.destroy()
    win.protocol("WM_DELETE_WINDOW",close)
    if Path(repo.get()).exists():load()
    tick()
