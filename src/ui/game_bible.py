import os,queue,threading,json
import tkinter as tk
from tkinter import ttk,messagebox,filedialog
from pathlib import Path
from src.ai.game_bible import *
from src.ai.asset_factory import inspect_plan,register_plan,next_batch
from src.ai.prompt_director import chat,chatgpt_web_chat,router_chat,router_models,ROUTER_MODELS

def bible_window(app,parent=None,on_close=None):
    reg=app.registry;parent=parent or app.root
    win=tk.Toplevel(parent);win.title("Game Bible · V7300");win.geometry("1020x760");win.transient(parent);win.grab_set()
    body=ttk.Frame(win,padding=12);body.pack(fill="both",expand=True)
    saved=load_bible(reg.root) or {"name":"PixelFantasy","context":PIXEL_CONTEXT,"style":PIXEL_STYLE}
    head=ttk.Frame(body);head.pack(fill="x")
    name=tk.StringVar(value=saved["name"]);pack=tk.StringVar(value="pixelfantasy");maximum=tk.StringVar(value="24")
    default_source=("9Router" if os.environ.get("NINEROUTER_KEY") else
                    "Muse Web" if os.environ.get("MUSE_GATEWAY_KEY") else "GPT Web")
    source=tk.StringVar(value=default_source)
    model=tk.StringVar(value=os.environ.get("NINEROUTER_TEXT_MODEL") or ROUTER_MODELS[0])
    for label,var,width in (("Game",name,20),("Pack",pack,18),("Tối đa (1–60)",maximum,5)):
        ttk.Label(head,text=label).pack(side="left",padx=3);ttk.Entry(head,textvariable=var,width=width).pack(side="left")
    ttk.Label(head,text="Nguồn AI").pack(side="left",padx=(6,1))
    source_box=ttk.Combobox(head,textvariable=source,values=["GPT Web","Muse Web","9Router"],state="readonly",width=12)
    source_box.pack(side="left",padx=4)
    model_label=ttk.Label(head,text="Model");model_label.pack(side="left",padx=(4,1))
    model_box=ttk.Combobox(head,textvariable=model,values=ROUTER_MODELS,width=25)
    model_box.pack(side="left")
    refresh_model_button=ttk.Button(head,text="Tải model")
    refresh_model_button.pack(side="left",padx=3)
    tabs=ttk.Notebook(body);tabs.pack(fill="both",expand=True,pady=8)
    def editor(title,value="",height=8):
        pane=ttk.Frame(tabs,padding=8);tabs.add(pane,text=title)
        text=tk.Text(pane,wrap="word",height=height);scroll=ttk.Scrollbar(pane,command=text.yview);text.configure(yscrollcommand=scroll.set);scroll.pack(side="right",fill="y");text.pack(fill="both",expand=True);text.insert("1.0",value);return text,pane
    context,_=editor("Thế giới & gameplay",saved["context"])
    style,_=editor("Art Direction",saved["style"])
    docs,docpane=editor("GDD · tài liệu nguồn")
    assets,assetpane=editor("Danh sách asset")
    preview,_=editor("Prompt & mapping")
    preview.configure(state="disabled")
    status=tk.StringVar(value="Hồ sơ mẫu PixelFantasy · chỉnh sửa theo tài liệu thật trước khi phân tích")
    ttk.Label(body,textvariable=status,wraplength=980).pack(anchor="w")
    def provider_controls(*_):
        provider=source.get()
        if provider=="9Router":
            model_label.configure(text="Model 9Router")
            model_box.configure(values=ROUTER_MODELS,state="normal")
            refresh_model_button.configure(state="normal")
            if model.get() in ("muse-chat","Model đang chọn trên ChatGPT Web",""):
                model.set(os.environ.get("NINEROUTER_TEXT_MODEL") or ROUTER_MODELS[0])
        elif provider=="Muse Web":
            model_label.configure(text="Model")
            model.set("muse-chat")
            model_box.configure(values=("muse-chat",),state="readonly")
            refresh_model_button.configure(state="disabled")
        else:
            model_label.configure(text="Model (chọn trên ChatGPT Web)")
            model.set("Model đang chọn trên ChatGPT Web")
            model_box.configure(values=(),state="disabled")
            refresh_model_button.configure(state="disabled")
    def refresh_models():
        if source.get()!="9Router":raise ValueError("Chỉ 9Router có danh sách model API")
        key=os.environ.get("NINEROUTER_KEY","").strip()
        if not key:raise ValueError("Thiếu NINEROUTER_KEY")
        models=router_models(key)
        model_box.configure(values=models)
        if model.get() not in models:model.set(models[0])
        status.set(f"Đã tải {len(models)} model từ 9Router")
    source.trace_add("write",provider_controls)
    refresh_model_button.configure(command=lambda:guard(refresh_models))
    def get(widget):return widget.get("1.0","end-1c").strip()
    def put(widget,value):
        widget.delete("1.0","end");widget.insert("1.0",value)
    def profile():return validate_bible(dict(name=name.get(),context=get(context),style=get(style)))
    def guard(fn):
        try:
            if app.registry is not reg:raise ValueError("Workspace changed")
            fn()
        except Exception as e:messagebox.showerror("Game Bible",str(e),parent=win)
    def load_docs():
        files=filedialog.askopenfilenames(parent=win,filetypes=[("Game design","*.md *.txt")])
        if files:put(docs,read_documents(files));tabs.select(docpane)
    def linked_docs():
        link=reg.root/"game-link.json"
        initial=""
        if link.exists():initial=json.loads(link.read_text(encoding="utf-8"))["root"]
        folder=filedialog.askdirectory(parent=win,initialdir=initial or str(reg.root),title="Chọn thư mục tài liệu game (docs)")
        if not folder:return
        # Nonrecursive selection: avoid accidentally collecting unrelated folders.
        files=filedialog.askopenfilenames(parent=win,initialdir=folder,filetypes=[("Game design","*.md *.txt")])
        if files:put(docs,read_documents(files));tabs.select(docpane)
    def save():
        save_bible(reg.root,profile());status.set("Đã lưu Game Bible vào workspace")
    messages=queue.Queue();running=False
    def analyze():
        nonlocal running
        if running:return
        p=profile();m=int(maximum.get());existing=known_ids(reg,pack.get())
        prompt=analysis_prompt(p,get(docs),m,existing)
        provider=source.get();selected=model.get().strip()
        if provider=="9Router":
            key=os.environ.get("NINEROUTER_KEY","").strip()
            if not key:raise ValueError("Thiếu NINEROUTER_KEY")
            if not selected:raise ValueError("Chọn model 9Router")
            request=lambda text,api_key:router_chat(text,api_key,selected)
        elif provider=="Muse Web":
            key=os.environ.get("MUSE_GATEWAY_KEY","").strip()
            if not key:raise ValueError("Thiếu MUSE_GATEWAY_KEY")
            request=chat
        else:
            key=""
            request=chatgpt_web_chat
        if not messagebox.askyesno("AI phân tích",f"Gửi hồ sơ và {len(get(docs))} ký tự tài liệu đã xem trước đến {provider}? Tối đa {m} asset mới. Không tự tạo ảnh.",parent=win):return
        running=True;analyze_button.configure(state="disabled");status.set("Đang phân tích tài liệu…")
        def worker():
            try:
                reply=request(prompt,key)
                messages.put(("done",parse_analysis(reply,p["name"],m,existing)))
            except Exception as e:messages.put(("error",str(e)))
        threading.Thread(target=worker,daemon=True).start();win.after(100,poll)
    def poll():
        nonlocal running
        try:kind,result=messages.get_nowait()
        except queue.Empty:win.after(100,poll);return
        running=False;analyze_button.configure(state="normal")
        if kind=="error":status.set("Dừng: "+result);return
        if messagebox.askyesno("Kết quả",f"AI đề xuất {len(result[1])} asset mới. Thay nội dung hồ sơ và danh sách đang chỉnh? Chưa lưu.",parent=win):
            p,rows=result;put(context,p["context"]);put(style,p["style"]);put(assets,rows_text(rows));tabs.select(assetpane)
        status.set("Xem lại kết quả rồi lưu hồ sơ / xem trước job")
    state={}
    ref=tk.StringVar(value="")
    draft=load_draft(reg.root)
    if draft:
        for widget,field in ((context,"context"),(style,"style"),(docs,"docs"),(assets,"assets")):put(widget,draft[field])
        for var,field in ((name,"name"),(pack,"pack"),(maximum,"maximum"),(source,"source"),(model,"model"),(ref,"reference")):var.set(draft[field])
        status.set("Đã khôi phục bản nháp Game Bible từ workspace")
    provider_controls()
    def draft_data():
        return dict(name=name.get(),context=get(context),style=get(style),docs=get(docs),assets=get(assets),
                    pack=pack.get(),maximum=maximum.get(),source=source.get(),model=model.get(),reference=ref.get())
    def draft_save():
        save_draft(reg.root,draft_data());status.set("Đã lưu bản nháp local (bao gồm tài liệu đã chọn)")
    baseline=draft_data()
    def maybe_save_draft():
        previous=load_draft(reg.root) or baseline
        if draft_data()==previous:return True
        answer=messagebox.askyesnocancel("Lưu bản nháp","Lưu thay đổi của hồ sơ, tài liệu và danh sách asset vào workspace local?",parent=win)
        if answer is None:return False
        if answer:draft_save()
        return True
    def select_ref():
        filename=filedialog.askopenfilename(parent=win,filetypes=[("Image","*.png *.jpg *.jpeg *.webp")])
        if filename:
            from src.ai.references import store_reference
            ref.set(store_reference(reg.root,filename));status.set("Đã lưu ảnh mẫu phong cách: "+ref.get()[:12])
    def clear_ref():ref.set("");status.set("Bỏ ảnh thủ công; dùng thiết lập Reference Studio")
    def calculate():
        specs=compile_catalog(profile(),parse_rows(get(assets)),pack.get())
        provider=app.provider.get()
        from src.ai.reference_studio import apply_references
        specs=apply_references(reg,specs,provider,ref.get())
        rows=inspect_plan(reg,specs,provider)
        return specs,rows,provider
    def show():
        specs,rows,provider=calculate();state.update(specs=specs,rows=rows,provider=provider)
        preview.configure(state="normal");put(preview,"\n\n".join(r["state"]+" · "+r["id"]+"\n"+r["prompt"]+"\n"+("\n".join(k+": "+r[k] for k in ("reference_digest","layout_digest") if k in r)+"\n")+"\n".join(r["paths"]) for r in rows));preview.configure(state="disabled");tabs.select(preview.master)
        status.set(f"{sum(r['cells'] for r in rows)} assets · {len(rows)} jobs · {sum(r['state']=='conflict' for r in rows)} xung đột")
    def register():
        if running:raise ValueError("Chờ AI phân tích hoàn tất")
        specs,rows,provider=calculate()
        if specs!=state.get("specs") or rows!=state.get("rows") or provider!=state.get("provider"):
            show();raise ValueError("Xem lại prompt và mapping trước khi lưu")
        if messagebox.askyesno("Lưu kế hoạch",f"Lưu {len(specs)} job, chưa gửi tạo ảnh?",parent=win):
            register_plan(reg,specs,provider);save_bible(reg.root,profile());save_draft(reg.root,draft_data());app.refresh();show()
    def run():
        if running:raise ValueError("Chờ AI phân tích hoàn tất")
        specs,rows,provider=calculate()
        if specs!=state.get("specs") or rows!=state.get("rows") or provider!=state.get("provider"):
            show();raise ValueError("Xem lại kế hoạch trước khi chạy")
        if not messagebox.askyesno("Tạo ảnh","Lưu kế hoạch và chuẩn bị tối đa 10 job mới?",parent=win):return
        register_plan(reg,specs,provider);save_bible(reg.root,profile());save_draft(reg.root,draft_data())
        ids=next_batch(reg,[s["id"] for s in specs],10);app.refresh()
        if not ids:raise ValueError("Không có job mới; dùng Tiếp tục với lượt cũ")
        win.destroy()
        if parent is not app.root:parent.destroy()
        app.guard(lambda:app.start(ids))
    def close():
        if running:status.set("Đang chờ phản hồi AI; đóng sau khi hoàn tất");return
        if not maybe_save_draft():return
        win.destroy()
        if parent is not app.root:parent.grab_set()
        if on_close:on_close()
    def refs():
        from src.ui.reference_studio import reference_window
        reference_window(win,reg.root,lambda:status.set("Đã cập nhật thư viện; xem trước job lại"))
    bar=ttk.Frame(body);bar.pack(fill="x",pady=8)
    for label,fn in (("Nhập nhiều GDD",load_docs),("Từ thư mục game",linked_docs),("Lưu hồ sơ",save),("Lưu nháp",draft_save),("Ảnh mẫu",select_ref),("Bỏ ảnh mẫu",clear_ref),("Reference Studio",refs)):
        ttk.Button(bar,text=label,command=lambda fn=fn:guard(fn)).pack(side="left",padx=3)
    actions=ttk.Frame(body);actions.pack(fill="x",pady=(0,4))
    for label,fn in (("Xem trước job",show),("Lưu hàng đợi",register),("Chạy lượt mới",run)):
        ttk.Button(actions,text=label,command=lambda fn=fn:guard(fn)).pack(side="left",padx=3)
    analyze_button=ttk.Button(actions,text="AI phân tích",command=lambda:guard(analyze));analyze_button.pack(side="left",padx=4)
    win.protocol("WM_DELETE_WINDOW",lambda:guard(close))
