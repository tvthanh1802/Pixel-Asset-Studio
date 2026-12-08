import tkinter as tk
from tkinter import ttk,messagebox,filedialog
from pathlib import Path
import json
from src.ai.asset_factory import CATEGORIES,compile_list,inspect_plan,register_plan,next_batch
from src.core.registry import STYLE
from src.ai.prompts import PROFILES

def ai_factory_window(app, open_samples=False):
    reg=app.registry
    win=tk.Toplevel(app.root);win.title("AI Asset Factory V7300");win.geometry("1080x780");win.transient(app.root);win.grab_set()
    body=ttk.Frame(win,padding=14);body.pack(fill="both",expand=True)
    ttk.Label(body,text="AI Asset Factory · Tạo ảnh hàng loạt",style="Title.TLabel").pack(anchor="w")
    bar=ttk.Frame(body);bar.pack(fill="x",pady=8)
    pack=tk.StringVar(value="pixelfantasy");category=tk.StringVar(value="item");grid=tk.StringVar(value="2");limit=tk.StringVar(value="10");provider=tk.StringVar(value=app.provider.get())
    for label,var,opts,width in (("Pack",pack,None,18),("Loại",category,list(CATEGORIES),14),("Lưới N×N",grid,["1","2","3","4"],5),("Lượt tối đa",limit,None,6),("Nguồn",provider,["Muse","ComfyUI"],10)):
        ttk.Label(bar,text=label).pack(side="left",padx=3)
        widget=ttk.Combobox(bar,textvariable=var,values=opts,state="readonly",width=width) if opts else ttk.Entry(bar,textvariable=var,width=width)
        widget.pack(side="left",padx=2)
    premium=tk.BooleanVar(value=True)
    ttk.Checkbutton(body,text="Premium Prompt V4000 (mô tả theo loại asset)",variable=premium).pack(anchor="w")
    ttk.Label(body,text="Phong cách chung (áp dụng cho tất cả ảnh)").pack(anchor="w")
    style=tk.Text(body,height=3,wrap="word");style.pack(fill="x");style.insert("1.0",STYLE)
    from src.ai.game_bible import load_bible,GRIDS
    bible=load_bible(reg.root)
    if bible:
        style.delete("1.0","end");style.insert("1.0",bible["style"]+"\nGame: "+bible["name"]+". "+bible["context"][:1900])
    def recommend():grid.set(str(GRIDS[category.get()]))
    controls=ttk.Frame(body);controls.pack(fill="x")
    ttk.Button(controls,text="Đề xuất lưới theo loại asset",command=recommend).pack(side="left")
    def refs():
        from src.ui.reference_studio import reference_window
        reference_window(win,reg.root,lambda:guard(show))
    ttk.Button(controls,text="Reference Studio",command=refs).pack(side="left",padx=8)
    ttk.Label(body,text="Danh sách: asset_id | mô tả ảnh (mỗi dòng một asset, tối đa 5.000)").pack(anchor="w",pady=(8,3))
    entries=tk.Text(body,height=7,wrap="none");entries.pack(fill="x");entries.insert("1.0","moonroot_seed | magical moonroot seed\nbronze_pickaxe | bronze mining pickaxe\nherbal_potion | green healing herb potion\nriver_stone | smooth river stone")
    tabs=ttk.Notebook(body);tabs.pack(fill="both",expand=True,pady=8)
    page=ttk.Frame(tabs);tabs.add(page,text="Danh sách job")
    tree=ttk.Treeview(page,columns=("state","cells","path"),show="tree headings")
    tree.heading("#0",text="ID job");tree.column("#0",width=280)
    for k,label,w in (("state","Trạng thái",100),("cells","Số ảnh",60),("path","File đầu tiên",450)):
        tree.heading(k,text=label);tree.column(k,width=w)
    scroll=ttk.Scrollbar(page,command=tree.yview);tree.configure(yscrollcommand=scroll.set);scroll.pack(side="right",fill="y");tree.pack(fill="both",expand=True)
    detail=ttk.Frame(tabs);tabs.add(detail,text="Prompt / mapping")
    prompt=tk.Text(detail,wrap="word",state="disabled");prompt.pack(fill="both",expand=True)
    info=tk.StringVar();ttk.Label(body,textvariable=info,wraplength=1000).pack(anchor="w")
    state={}
    source_ref={"digest":"","category":""}
    def plan():
        if reg is not app.registry:raise ValueError("Dự án đã thay đổi")
        specs=compile_list(entries.get("1.0","end"),pack.get(),category.get(),style.get("1.0","end"),int(grid.get()),premium.get())
        from src.ai.reference_studio import apply_references
        specs=apply_references(reg,specs,provider.get(),manual=source_ref["digest"] if source_ref["category"]==category.get() else "")
        return specs,inspect_plan(reg,specs,provider.get())
    def show():
        specs,rows=plan();state.update(specs=specs,rows=rows,provider=provider.get())
        tree.delete(*tree.get_children())
        for r in rows:tree.insert("","end",iid=r["id"],text=r["id"],values=(r["state"],r["cells"],r["paths"][0]))
        info.set(f"{len(rows)} yêu cầu · {sum(r['cells'] for r in rows)} asset · {sum(r['state']=='conflict' for r in rows)} xung đột")
    def current():
        specs,rows=plan()
        if specs!=state.get("specs") or rows!=state.get("rows") or provider.get()!=state.get("provider"):show();raise ValueError("Kế hoạch thay đổi; xem lại trước khi chạy")
        return specs,rows
    def selected(*_):
        if not tree.selection():return
        r=next((r for r in state.get("rows",[]) if r["id"]==tree.selection()[0]),None)
        if r:
            prompt.configure(state="normal");prompt.delete("1.0","end");prompt.insert("1.0",r["prompt"]+"\n\n"+"\n".join(k+": "+r[k] for k in ("reference_digest","layout_digest") if k in r)+"\n"+"\n".join(r["paths"]));prompt.configure(state="disabled")
    def import_text():
        p=filedialog.askopenfilename(parent=win,filetypes=[("Text","*.txt *.csv"),("All","*.*")])
        if p:
            with Path(p).open("rb") as f:raw=f.read(2_000_001)
            if len(raw)>2_000_000:raise ValueError("File quá lớn")
            text=raw.decode("utf-8-sig")
            entries.delete("1.0","end");entries.insert("1.0",text);show()
    def save():
        specs,rows=current()
        p=filedialog.asksaveasfilename(parent=win,defaultextension=".json")
        if p:
            with Path(p).open("x",encoding="utf-8") as f:json.dump({"specs":specs,"jobs":rows,"provider":provider.get()},f,ensure_ascii=False,indent=2)
    def register():
        specs,_=current();register_plan(reg,specs,provider.get());app.refresh();show()
    def run():
        specs,_=current()
        n=int(limit.get())
        if not 1<=n<=100:raise ValueError("Lượt tối đa 1–100")
        register_plan(reg,specs,provider.get())
        ids=next_batch(reg,[s["id"] for s in specs],n)
        app.refresh();show()
        if not ids:raise ValueError("Không có job mới; dùng Tiếp tục để xử lý lượt đã ghi nhận")
        app.provider.set(provider.get());win.destroy();app.guard(lambda:app.start(ids))
    sample_status=tk.StringVar(value="Mẫu Git: chưa chọn")
    ttk.Label(controls,textvariable=sample_status).pack(side="left",padx=6)
    def open_git():
        from src.ui.git_samples import samples_window
        def apply(kind,digest,rows):
            # Reuse existing provider/mapping and quality gates; never start a job here.
            if reg is not app.registry:raise ValueError("Dự án đã thay đổi")
            category.set(kind);provider.set("Muse");recommend()
            source_ref.update(digest=digest,category=kind)
            sample_status.set("Mẫu Git: "+kind+" · "+digest[:8])
            if rows is not None:
                entries.delete("1.0","end")
                entries.insert("1.0","\n".join(r["id"]+" | "+r["description"] for r in rows))
                premium.set(True)
            # Show validation errors without losing the chosen draft.
            guard(show)
        samples_window(win,reg.root,style.get("1.0","end").strip(),category.get(),apply)
    def clear_git():
        source_ref.update(digest="",category="")
        sample_status.set("Mẫu Git: chưa chọn");guard(show)
    ttk.Button(controls,text="Kho mẫu Git",command=lambda:guard(open_git)).pack(side="left",padx=3)
    ttk.Button(controls,text="Bỏ mẫu Git",command=clear_git).pack(side="left",padx=3)
    def director():
        from src.ui.prompt_director import director_dialog
        def apply(rows):
            entries.delete("1.0","end")
            entries.insert("1.0","\n".join(r["id"]+" | "+r["description"] for r in rows))
            premium.set(True);show()
        director_dialog(win,reg.root,category.get(),style.get("1.0","end").strip(),apply)
    def bible_dialog():
        from src.ui.game_bible import bible_window
        def reload_profile():
            updated=load_bible(reg.root)
            if updated:
                style.delete("1.0","end");style.insert("1.0",updated["style"]+"\nGame: "+updated["name"]+". "+updated["context"][:1900])
        bible_window(app,win,reload_profile)
    def guard(fn):
        try:fn()
        except Exception as e:messagebox.showerror("AI Asset Factory",str(e),parent=app.root)
    tree.bind("<<TreeviewSelect>>",selected)
    buttons=ttk.Frame(body);buttons.pack(fill="x",pady=8)
    for label,fn in (("Game Bible",bible_dialog),("AI viết prompt",director),("Nhập danh sách TXT",import_text),("Xem trước",show),("Xuất prompt JSON",save),("Lưu danh mục",register),("Chạy lượt mới",run)):
        ttk.Button(buttons,text=label,command=lambda fn=fn:guard(fn)).pack(side="left",padx=3)
    show()
    if open_samples:win.after_idle(lambda:guard(open_git))
