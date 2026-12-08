"""Technical and advisory AI review, cleanup, and per-cell repair."""
import json
import os
import queue
import threading
import tkinter as tk
from tkinter import ttk,messagebox,simpledialog,filedialog
from pathlib import Path
from PIL import Image,ImageTk
from src.quality.sheet_quality import inspect_sheet,retry_plan
from src.quality.visual_review import review_input,request_review,save_review,current_reviews
from src.quality.cell_repair import repair_plan,apply_repair
from src.processing.image_tools import clean_sprite
from src.ai.prompt_director import ROUTER_MODELS


def quality_window(app):
    reg=app.registry
    win=tk.Toplevel(app.root);win.title("Asset QA · V7200");win.geometry("1100x720")
    win.transient(app.root);win.grab_set()
    body=ttk.Frame(win,padding=14);body.pack(fill="both",expand=True)
    ttk.Label(body,text="Visual Quality Control",style="Title.TLabel").pack(anchor="w")
    ttk.Label(body,text="AI chỉ tư vấn; cần duyệt thủ công trước khi xuất. Chọn tối đa 16 ô/lần kiểm tra AI.").pack(anchor="w")
    ids=[r["id"] for r in reg.rows() if r["status"]!="pending"]
    selection=tk.StringVar(value=ids[0] if ids else "")
    combo=ttk.Combobox(body,textvariable=selection,values=ids,state="readonly");combo.pack(fill="x",pady=8)
    pane=ttk.Frame(body);pane.pack(fill="both",expand=True)
    left=ttk.Frame(pane);left.pack(side="left",fill="both",expand=True)
    tree=ttk.Treeview(left,columns=("technical","ai","name"),show="tree headings",selectmode="extended")
    tree.heading("#0",text="Ô");tree.column("#0",width=48,stretch=False)
    for key,title,w in (("technical","Kỹ thuật",90),("ai","AI",95),("name","Nội dung dự kiến",285)):
        tree.heading(key,text=title);tree.column(key,width=w)
    scroll=ttk.Scrollbar(left,command=tree.yview);tree.configure(yscrollcommand=scroll.set);scroll.pack(side="right",fill="y");tree.pack(fill="both",expand=True)
    right=ttk.Frame(pane,width=380);right.pack(side="right",fill="both",padx=(10,0));right.pack_propagate(False)
    preview=ttk.Label(right);preview.pack(pady=8)
    output=tk.Text(right,wrap="word",height=10,state="disabled");output.pack(fill="both",expand=True)
    status=tk.StringVar();ttk.Label(body,textvariable=status,wraplength=1030).pack(anchor="w",pady=4)
    source=tk.StringVar(value="9Router" if os.environ.get("NINEROUTER_KEY") else "Muse Chat")
    model=tk.StringVar(value=os.environ.get("NINEROUTER_TEXT_MODEL") or ROUTER_MODELS[0])
    bar=ttk.Frame(body);bar.pack(fill="x")
    ttk.Combobox(bar,textvariable=source,values=["Muse Chat","9Router"],state="readonly",width=12).pack(side="left")
    ttk.Combobox(bar,textvariable=model,values=ROUTER_MODELS,width=23).pack(side="left",padx=4)
    state={};messages=queue.Queue();running=False
    def guard(fn):
        try:
            if app.registry is not reg or app.busy:raise ValueError("Workspace changed or batch is running")
            if running:raise ValueError("Đang phân tích AI; vui lòng chờ")
            fn()
        except Exception as exc:messagebox.showerror("Asset QA",str(exc),parent=win)
    def indices():
        return [int(i) for i in tree.selection()]
    def one():
        selected=indices()
        if len(selected)!=1:raise ValueError("Chọn đúng một ô")
        return selected[0]
    def detail(*_):
        chosen=indices()
        if not chosen or state.get("report",{}).get("sheet")!=selection.get():return
        i=chosen[0];sid=selection.get();_,spec=reg.get(sid)
        c=state["report"]["cells"][i-1];v=state["ai"].get(i)
        text=spec["cells"][i-1]["name"]+"\n"+c["path"]+"\n"+"\n".join(c["errors"]+c["warnings"])
        if v:text+="\nAI: "+v["verdict"]+" · "+v["reason"]
        output.configure(state="normal");output.delete("1.0","end");output.insert("1.0",text);output.configure(state="disabled")
        try:
            with Image.open(reg.cells(sid)[i-1]) as im:
                im=im.convert("RGBA");im=im.resize((im.width*max(1,192//max(im.size)),im.height*max(1,192//max(im.size))),Image.Resampling.NEAREST);im.thumbnail((260,260))
            preview.image=ImageTk.PhotoImage(im);preview.configure(image=preview.image)
        except (OSError,ValueError):preview.configure(image="")
    def inspect():
        sid=selection.get();report=inspect_sheet(reg,sid);_,spec=reg.get(sid)
        ai={v["index"]:v for v in current_reviews(reg,sid)}
        state.update(report=report,ai=ai);tree.delete(*tree.get_children())
        for c in report["cells"]:
            i=c["index"];tree.insert("","end",iid=str(i),text=str(i),values=(c["state"],ai.get(i,{}).get("verdict","—"),spec["cells"][i-1]["name"]))
        status.set(f"{sid} · {report['counts']} · {len(ai)} ô có nhận xét AI hiện hành · "+(report["source_warning"] or ""))
        if tree.get_children():tree.selection_set(tree.get_children()[0]);detail()
    def ai_review():
        nonlocal running
        snapshot=review_input(reg,selection.get(),indices());provider=source.get();m=model.get().strip()
        key=os.environ.get("NINEROUTER_KEY" if provider=="9Router" else "MUSE_GATEWAY_KEY","")
        if not key:raise ValueError("Thiếu key Gateway")
        if not messagebox.askyesno("AI kiểm tra",f"Gửi ảnh {len(snapshot['indices'])} ô và mô tả tới {provider}? Chọn model hỗ trợ hình ảnh; không tự duyệt.",parent=win):return
        running=True;combo.configure(state="disabled");status.set("Đang chờ AI…")
        def work():
            try:messages.put(("ok",request_review(snapshot,provider,key,m)))
            except Exception as exc:messages.put(("error",str(exc)))
        def poll():
            nonlocal running
            try:kind,data=messages.get_nowait()
            except queue.Empty:win.after(100,poll);return
            running=False;combo.configure(state="readonly")
            if kind=="error":status.set("AI chưa xác nhận: "+data);return
            try:save_review(reg,snapshot,provider,m,data);inspect()
            except Exception as exc:status.set(str(exc))
        threading.Thread(target=work,daemon=True).start();win.after(100,poll)
    def save():
        p=filedialog.asksaveasfilename(parent=win,defaultextension=".json")
        if p:
            with Path(p).open("x",encoding="utf-8") as f:json.dump({**state["report"],"ai_advisory":list(state["ai"].values())},f,ensure_ascii=False,indent=2)
    def revise():
        text=simpledialog.askstring("Sửa cả sheet","Nêu lỗi cần sửa",parent=win)
        if text:status.set("Pending: "+retry_plan(reg,selection.get(),text));app.refresh()
    def repair():
        i=one();text=simpledialog.askstring("Sửa riêng ô","Nêu lỗi cần sửa; giữ ảnh gốc. Chỉ lập job.",parent=win)
        if text:status.set("Pending: "+repair_plan(reg,selection.get(),i,text));app.refresh()
    def apply():
        if messagebox.askyesno("Áp dụng ứng viên","Bạn đã xem ảnh ứng viên và muốn thay đúng ô gốc? Có thể hoàn tác.",parent=win):
            target=apply_repair(reg,selection.get());selection.set(target);app.refresh();inspect()
    def cleanup():
        i=one();sid=selection.get();row,s=reg.get(sid)
        if row["status"]!="review" or s.get("category") in ("tile","tileset","animation"):
            raise ValueError("Chỉ căn lại sprite tĩnh đang review; không làm lệch frame hay tile")
        tolerance=simpledialog.askinteger("Tách nền","Dung sai màu nền phẳng (0–80)",initialvalue=12,minvalue=0,maxvalue=80,parent=win)
        if tolerance is None:return
        with Image.open(reg.cells(sid)[i-1]) as im:
            result=clean_sprite(im,(s["width"],s["height"]),tolerance,padding=min(2,(min(s["width"],s["height"])-1)//2),anchor="center" if s.get("category") in ("item","icon","portrait") else "bottom")
        image=result.resize((result.width*max(1,192//max(result.size)),result.height*max(1,192//max(result.size))),Image.Resampling.NEAREST)
        preview.image=ImageTk.PhotoImage(image);preview.configure(image=preview.image)
        if messagebox.askyesno("Xem trước","Áp dụng ảnh vừa xem? Giữ bản undo.",parent=win):
            reg.replace_cell(sid,i-1,result);inspect()
        else:detail()
    def undo():
        reg.undo_cell(selection.get(),one()-1);inspect()
    def approve():
        if messagebox.askyesno("Duyệt","Đã xem đủ mọi ô và xác nhận đúng nội dung, quyền sử dụng?",parent=win):
            reg.approve(selection.get());app.refresh();inspect()
    def close():
        if running:status.set("Chờ AI trả lời trước khi đóng");return
        win.destroy()
    for label,fn in (("AI kiểm tra ô",ai_review),("Kiểm tra kỹ thuật",inspect),("Xuất báo cáo",save)):
        ttk.Button(bar,text=label,command=lambda fn=fn:guard(fn)).pack(side="left",padx=3)
    actions=ttk.Frame(body);actions.pack(fill="x",pady=8)
    for label,fn in (("Tách nền / căn sprite",cleanup),("Hoàn tác",undo),("Tạo lại ô",repair),("Áp dụng ứng viên",apply),("Tạo lại cả sheet",revise),("Duyệt",approve)):
        ttk.Button(actions,text=label,command=lambda fn=fn:guard(fn)).pack(side="left",padx=3)
    tree.bind("<<TreeviewSelect>>",detail);combo.bind("<<ComboboxSelected>>",lambda _:guard(inspect))
    win.protocol("WM_DELETE_WINDOW",close)
    if ids:guard(inspect)
    else:status.set("Chưa có sheet đã tải ảnh")
