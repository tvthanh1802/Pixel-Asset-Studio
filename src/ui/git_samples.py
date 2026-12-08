"""Browse vetted Git asset samples and hand an AI plan to the existing Factory."""
import io
import os
import queue
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
from src.ai.asset_factory import CATEGORIES
from src.ai.git_samples import catalog, sample, reference, improve
from src.ai.prompt_director import ROUTER_MODELS
from src.ai.game_bible import load_bible

def samples_window(parent, root, style, initial_category, on_apply):
    win=tk.Toplevel(parent);win.title("Kho mẫu Git · AI cải tiến");win.geometry("1120x760");win.minsize(900,650)
    win.transient(parent);win.grab_set()
    body=ttk.Frame(win,padding=14);body.pack(fill="both",expand=True)
    ttk.Label(body,text="Kho mẫu Git · Art Direction",style="Title.TLabel").pack(anchor="w")
    ttk.Label(body,text="Ảnh CC0 thật · AI phân tích hình dáng và đề xuất asset mới · không tự chép vào game",style="Muted.TLabel").pack(anchor="w",pady=(0,8))
    pane=ttk.Panedwindow(body,orient="horizontal");pane.pack(fill="both",expand=True)
    left=ttk.Frame(pane,padding=8);right=ttk.Frame(pane,padding=8)
    pane.add(left,weight=1);pane.add(right,weight=2)
    rows=catalog();query=tk.StringVar();category=tk.StringVar(value=initial_category)
    ttk.Label(left,text=f"{len(rows)} mẫu đã kiểm tra · 2 nguồn Git").pack(anchor="w")
    ttk.Entry(left,textvariable=query).pack(fill="x",pady=4)
    tree=ttk.Treeview(left,show="tree",selectmode="browse",height=12);tree.pack(fill="both",expand=True)
    preview=ttk.Label(right,anchor="center",compound="top");preview.pack(fill="x")
    detail=tk.StringVar();ttk.Label(right,textvariable=detail,wraplength=660).pack(anchor="w",pady=5)
    config=ttk.Frame(right);config.pack(fill="x")
    count=tk.StringVar(value="8");provider=tk.StringVar(value="Muse Chat");model=tk.StringVar(value=ROUTER_MODELS[0])
    for label,var,values,width in (("Loại",category,list(CATEGORIES),12),("Số ảnh",count,None,4),("AI",provider,["Muse Chat","9Router"],10),("Model router",model,ROUTER_MODELS,22)):
        ttk.Label(config,text=label).pack(side="left",padx=2)
        if values:ttk.Combobox(config,textvariable=var,values=values,state="readonly",width=width).pack(side="left",padx=2)
        else:ttk.Entry(config,textvariable=var,width=width).pack(side="left",padx=2)
    brief=tk.Text(right,height=4,wrap="word");brief.pack(fill="x",pady=6)
    bible=load_bible(root)
    brief.insert("1.0",(bible["name"]+"\n"+bible["context"][:11500]) if bible else "PixelFantasy: Bright Cozy, original 16-bit top-down fantasy farming RPG. Greenhaven village, Greenwood forest, Ancient Mine, homestead. Warm natural palette, 16px tiles, 16x32 characters.")
    ttk.Label(right,text="Kết quả đề xuất (asset_id | mô tả) · xem lại trước khi gửi Muse").pack(anchor="w")
    output=tk.Text(right,height=6,wrap="word",state="disabled");output.pack(fill="both",expand=True)
    status=tk.StringVar(value="Chọn mẫu bên trái.");ttk.Label(body,textvariable=status,wraplength=1040).pack(anchor="w")
    state={"busy":False,"result":None};events=queue.Queue()
    def guard(fn):
        try:fn()
        except Exception as e:messagebox.showerror("Kho mẫu Git",str(e),parent=win)
    def selection():
        ids=tree.selection()
        if not ids:raise ValueError("Chọn mẫu")
        return ids[0]
    def invalidate(*_):
        state["result"]=None
    def selected(*_):
        invalidate()
        if not tree.selection():return
        row,raw=sample(selection())
        with Image.open(io.BytesIO(raw)) as im:pic=im.convert("RGBA")
        scale=min(420/pic.width,210/pic.height)
        scale=max(1,int(scale)) if scale>=1 else scale
        pic=pic.resize((max(1,round(pic.width*scale)),max(1,round(pic.height*scale))),Image.Resampling.NEAREST)
        preview.image=ImageTk.PhotoImage(pic);preview.configure(image=preview.image)
        category.set(row["category"])
        detail.set(f'{row["title"]} · {row["size"][0]}×{row["size"][1]} · {row["author"]} · CC0\n{row["notes"]}\n{row["repo"]}')
        status.set("Mẫu gốc giữ nguyên. Có thể chọn loại asset đích khác.")
    def refresh(*_):
        tree.delete(*tree.get_children())
        for r in rows:
            if query.get().casefold() in (r["title"]+" "+r["category"]+" "+r["notes"]).casefold():
                tree.insert("","end",iid=r["id"],text=r["title"])
        ids=tree.get_children()
        if ids:tree.selection_set(ids[0])
        else:invalidate()
    def fingerprint():
        return (selection(),category.get(),int(count.get()),provider.get(),model.get(),brief.get("1.0","end").strip())
    def ask():
        if state["busy"]:return
        args=fingerprint()
        if not 1<=args[2]<=25:raise ValueError("Số ảnh 1–25")
        key=os.getenv("MUSE_GATEWAY_KEY" if args[3]=="Muse Chat" else "NINEROUTER_KEY","")
        if not key:raise ValueError("Thiếu key local của AI")
        if not messagebox.askyesno("Gửi AI",f"Gửi ảnh mẫu CC0 và phần mô tả game đến {args[3]} để đề xuất {args[2]} asset mới?",parent=win):return
        state.update(busy=True,result=None);status.set("AI đang phân tích...");output.configure(state="normal");output.delete("1.0","end");output.configure(state="disabled")
        def work():
            try:events.put((args,improve(args[0],args[1],args[5],style,args[2],key,args[3],args[4]),None))
            except Exception as exc:events.put((args,None,str(exc)))
        threading.Thread(target=work,daemon=True).start()
    def poll():
        try:
            args,result,error=events.get_nowait()
        except queue.Empty:pass
        else:
            state["busy"]=False
            if error:status.set("AI lỗi: "+error[:500])
            else:
                try:current=fingerprint()
                except (ValueError,TypeError):current=None
                if current!=args:status.set("Thiết lập đã đổi; kết quả cũ không được áp dụng.")
                else:
                    state["result"]=(args,result)
                    output.configure(state="normal");output.delete("1.0","end");output.insert("1.0","\n".join(r["id"]+" | "+r["description"] for r in result));output.configure(state="disabled")
                    status.set(f"AI đề xuất {len(result)} asset. Bấm chuyển vào Factory để xem mapping và duyệt.")
        win.after(150,poll)
    def handoff(with_plan):
        if state["busy"]:raise ValueError("Chờ AI phản hồi")
        sid=selection();kind=category.get();result=None
        if with_plan:
            if state["result"] is None or state["result"][0]!=fingerprint():raise ValueError("Hãy phân tích lại với thiết lập hiện tại")
            result=state["result"][1]
            if not messagebox.askyesno("Áp dụng", "Thay danh sách mô tả hiện tại bằng đề xuất đã duyệt? Chưa gửi job tạo ảnh.",parent=win):return
        digest=reference(root,sid)
        on_apply(kind,digest,result)
        win.destroy();parent.grab_set()
    def close():
        if state["busy"]:raise ValueError("Chờ tác vụ AI hiện tại kết thúc")
        win.destroy();parent.grab_set()
    bar=ttk.Frame(body);bar.pack(fill="x",pady=8)
    for label,fn in (("AI đề xuất cải tiến",ask),("Chỉ dùng ảnh tham chiếu",lambda:handoff(False)),("Chuyển đề xuất + mẫu vào Factory",lambda:handoff(True)),("Đóng",close)):
        ttk.Button(bar,text=label,command=lambda fn=fn:guard(fn)).pack(side="left",padx=3)
    query.trace_add("write",refresh);tree.bind("<<TreeviewSelect>>",lambda *_:guard(selected))
    win.protocol("WM_DELETE_WINDOW",lambda:guard(close))
    refresh();win.after(150,poll)
