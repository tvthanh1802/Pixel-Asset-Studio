import os,queue,threading
import tkinter as tk
from tkinter import ttk,messagebox,filedialog
from src.ai.prompt_director import plan,load_settings,save_settings,router_chat,ROUTER_MODELS

def director_dialog(parent,root,category,style,on_result):
    win=tk.Toplevel(parent);win.title("AI Prompt Director V7300");win.geometry("720x530");win.transient(parent);win.grab_set()
    body=ttk.Frame(win,padding=16);body.pack(fill="both",expand=True)
    ttk.Label(body,text="Mô tả game, khu vực, tài nguyên muốn tạo").pack(anchor="w")
    brief=tk.Text(body,height=10,wrap="word");brief.pack(fill="both",expand=True)
    def load_gdd():
        from pathlib import Path
        path=filedialog.askopenfilename(parent=win,filetypes=[("Game design","*.md *.txt"),("All","*.*")])
        if not path:return
        try:
            with Path(path).open("rb") as f:raw=f.read(48001)
            if len(raw)>48000:raise ValueError("Tài liệu quá dài; chọn đoạn tối đa 12.000 ký tự")
            value=raw.decode("utf-8-sig")
            if not value.strip() or len(value)>12000:raise ValueError("Tài liệu trống hoặc quá 12.000 ký tự")
            brief.delete("1.0","end");brief.insert("1.0",value)
        except (OSError,ValueError) as exc:messagebox.showerror("Tài liệu",str(exc),parent=win)
    ttk.Button(body,text="Nhập GDD (.md / .txt)",command=load_gdd).pack(anchor="w")
    bar=ttk.Frame(body);bar.pack(fill="x",pady=8)
    settings=load_settings(root,category)
    from src.ai.game_bible import load_bible
    bible=load_bible(root)
    brief.insert("1.0",settings["game"])
    if bible:
        ttk.Label(body,text="Game Bible sẽ được đưa vào ngữ cảnh AI đã lưu").pack(anchor="w")
    
    total=tk.StringVar(value=str(settings["total"]));group=tk.StringVar(value=str(settings["group"]))
    for label,var in (("Số asset",total),("Mỗi câu hỏi (1–25)",group)):
        ttk.Label(bar,text=label).pack(side="left",padx=4);ttk.Entry(bar,textvariable=var,width=7).pack(side="left")
    sources=ttk.Frame(body);sources.pack(fill="x",pady=4)
    provider=tk.StringVar(value="Muse Chat")
    model=tk.StringVar(value=os.environ.get("NINEROUTER_TEXT_MODEL") or ROUTER_MODELS[0])
    ttk.Label(sources,text="AI phân tích").pack(side="left")
    ttk.Combobox(sources,textvariable=provider,values=["Muse Chat","9Router"],state="readonly",width=13).pack(side="left",padx=6)
    ttk.Label(sources,text="Model 9Router").pack(side="left")
    ttk.Combobox(sources,textvariable=model,values=ROUTER_MODELS,width=28).pack(side="left",padx=6)
    info=tk.StringVar(value="Muse Chat hoặc 9Router local · cần key Gateway tương ứng")
    ttk.Label(body,textvariable=info,wraplength=660).pack(anchor="w")
    event=threading.Event();messages=queue.Queue();running=False
    def start():
        nonlocal running
        try:
            n,g=int(total.get()),int(group.get());game=brief.get("1.0","end").strip()
            if not 1<=n<=5000 or not 1<=g<=25 or not (game or bible):raise ValueError("Nhập mô tả và số lượng hợp lệ")
            request_game=("Game Bible: "+bible["name"]+"\n"+bible["context"]+"\nRequested assets: "+game) if bible else game
            if len(request_game)>12000:raise ValueError("Game Bible + yêu cầu vượt 12.000 ký tự")
            source=provider.get();selected_model=model.get().strip()
            key_name="NINEROUTER_KEY" if source=="9Router" else "MUSE_GATEWAY_KEY"
            key=os.environ.get(key_name,"").strip()
            if not key:raise ValueError("Thiếu "+key_name)
            options={"request":lambda p,k:router_chat(p,k,selected_model),"cache_namespace":"9router:"+selected_model} if source=="9Router" else {}
            if not messagebox.askyesno(source,f"Gửi tối đa {(n+g-1)//g} yêu cầu tuần tự (nhóm đã cache sẽ không gửi lại). Xác nhận?",parent=win):return
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win);return
        try:save_settings(root,category,game or bible["name"],n,g)
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win);return
        event.clear();running=True;button.configure(state="disabled")
        def work():
            try:messages.put(("done",plan(root,request_game,category,style,n,g,key,event.is_set,lambda a,b:messages.put(("progress",f"{a}/{b} asset")),**options)))
            except Exception as e:messages.put(("error",str(e)))
        threading.Thread(target=work,daemon=True).start();poll()
    def poll():
        nonlocal running
        while True:
            try:kind,value=messages.get_nowait()
            except queue.Empty:break
            if kind=="progress":info.set(value)
            else:
                running=False;button.configure(state="normal")
                if kind=="error":info.set("Dừng: "+value+" · chạy lại cùng cấu hình để dùng cache")
                else:
                    if value and messagebox.askyesno("Kết quả",f"Đưa {len(value)} mô tả vào danh sách (thay danh sách hiện tại)?",parent=win):
                        win.destroy();parent.grab_set()
                        try:on_result(value)
                        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=parent)
                        return
                    info.set(f"Đã lưu {len(value)} asset vào cache")
        if running:win.after(100,poll)
    def close():
        if running:event.set();info.set("Dừng sau câu hỏi hiện tại");return
        win.destroy();parent.grab_set()
    button=ttk.Button(bar,text="Phân tích",command=start);button.pack(side="right")
    ttk.Button(bar,text="Dừng / đóng",command=close).pack(side="right",padx=5)
    win.protocol("WM_DELETE_WINDOW",close)
