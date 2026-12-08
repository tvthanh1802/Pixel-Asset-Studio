"""One production workspace, linked to the existing planning and QA tools."""
import tkinter as tk
from tkinter import ttk,messagebox,simpledialog
from src.factory.production import production_state,new_jobs


def production_window(app):
    reg=app.registry
    win=tk.Toplevel(app.root);win.title("Production Center · V7300");win.geometry("1120x720");win.minsize(900,580)
    win.transient(app.root);win.grab_set()
    body=ttk.Frame(win,padding=14);body.pack(fill="both",expand=True)
    header=ttk.Frame(body,style="Panel.TFrame",padding=16);header.pack(fill="x")
    ttk.Label(header,text="Production Center",style="Title.TLabel").pack(anchor="w")
    ttk.Label(header,text="Lập kế hoạch · Tạo ảnh · Kiểm tra · Xuất game",style="Muted.TLabel").pack(anchor="w")
    cards=ttk.Frame(body);cards.pack(fill="x",pady=10)
    metrics={}
    for i,(label,keys,style) in enumerate((("CHỜ TẠO",("create",),"pending"),("ĐANG THEO DÕI",("resume","recover"),"review"),("CHỜ DUYỆT",("review","repair"),"review"),("ĐÃ DUYỆT / XUẤT",("export","exported"),"approved"))):
        cards.columnconfigure(i,weight=1,uniform="metrics")
        card=ttk.Frame(cards,style="Panel.TFrame",padding=12);card.grid(row=0,column=i,sticky="ew",padx=4)
        ttk.Label(card,text=label,style="Muted.TLabel").pack(anchor="w")
        value=tk.StringVar(value="0");ttk.Label(card,textvariable=value,style=style+".Metric.TLabel").pack(anchor="w")
        metrics[keys]=value
    top=ttk.Frame(body);top.pack(fill="x")
    def guard(fn):
        try:
            if app.registry is not reg or app.busy:raise ValueError("Workspace changed or a batch is running")
            fn()
        except Exception as exc:messagebox.showerror("Production Center",str(exc),parent=win)
    def open_tool(fn):
        win.destroy();app.guard(lambda:fn(app))
    from src.ui.game_bible import bible_window
    from src.ui.ai_factory import ai_factory_window
    from src.ui.consistency import consistency_window
    from src.ui.advanced import character_window
    from src.ui.integration import integration_window
    from src.ui.sheet_quality import quality_window
    from src.ui.vfx import vfx_window
    for label,fn in (("Game Bible",bible_window),("AI Asset Factory",ai_factory_window),("Hồ sơ nhân vật",character_window),("Đồng nhất nhân vật",consistency_window),("Quét Godot",integration_window),("Kiểm tra ảnh",quality_window),("VFX Studio",vfx_window)):
        ttk.Button(top,text=label,command=lambda fn=fn:guard(lambda:open_tool(fn))).pack(side="left",padx=3)
    pane=ttk.Frame(body);pane.pack(fill="both",expand=True,pady=8)
    table=ttk.Treeview(pane,columns=("category","cells","status","action","muse"),show="tree headings",selectmode="extended")
    table.heading("#0",text="Sheet ID");table.column("#0",width=340)
    for key,title,w in (("category","Loại",150),("cells","Số ô",70),("status","Trạng thái",120),("action","Bước tiếp theo",140),("muse","Gateway",110)):
        table.heading(key,text=title);table.column(key,width=w)
    scroll=ttk.Scrollbar(pane,command=table.yview);table.configure(yscrollcommand=scroll.set);scroll.pack(side="right",fill="y");table.pack(fill="both",expand=True)
    def refresh():
        data=production_state(reg);table.delete(*table.get_children())
        for keys,value in metrics.items():value.set(str(sum(data["counts"].get(k,0) for k in keys)))
        for r in data["rows"]:table.insert("","end",iid=r["id"],text=r["id"],values=(r["category"],r["cells"],r["status"],r["action"],r["muse_state"]))
    def create():
        limit=simpledialog.askinteger("Lượt mới","Tối đa số job",initialvalue=10,minvalue=1,maxvalue=100,parent=win)
        if limit is None:return
        ids=new_jobs(reg,table.selection(),limit)
        win.destroy();app.guard(lambda:app.start(ids))
    def export():
        ids=list(table.selection())
        if not ids or any(reg.get(i)[0]["status"] not in ("approved","exported") for i in ids):
            raise ValueError("Chọn các sheet đã duyệt")
        project=app.choose_game()
        if not project:return
        for sid in ids:reg.export_preflight(sid,project)
        if messagebox.askyesno("Xuất Godot",f"Xuất {len(ids)} sheet đã duyệt? Không ghi đè file khác nội dung.",parent=win):
            for sid in ids:reg.export(sid,project)
            app.refresh();refresh()
    bar=ttk.Frame(body);bar.pack(fill="x")
    for label,fn in (("Làm mới",refresh),("Tạo job đã chọn",create),("Tiếp tục lượt cũ",lambda:(win.destroy(),app.resume())),("Xuất đã duyệt",export)):
        ttk.Button(bar,text=label,style="Primary.TButton" if label=="Tạo job đã chọn" else "TButton",command=lambda fn=fn:guard(fn)).pack(side="left",padx=4)
    ttk.Label(body,text="create: job mới · resume: lượt cũ · recover: ảnh đã tải · repair: ứng viên sửa · review: chờ duyệt").pack(anchor="w",pady=8)
    refresh()
