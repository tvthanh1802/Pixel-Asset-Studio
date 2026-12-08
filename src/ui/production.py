"""One production workspace, linked to the existing planning and QA tools."""
import tkinter as tk
from tkinter import ttk,messagebox,simpledialog
from src.factory.production import production_state,new_jobs


def production_window(app):
    reg=app.registry
    win=tk.Toplevel(app.root);win.title("Production Center · V7000");win.geometry("1020x650")
    win.transient(app.root);win.grab_set()
    body=ttk.Frame(win,padding=14);body.pack(fill="both",expand=True)
    ttk.Label(body,text="Production Center",style="Title.TLabel").pack(anchor="w")
    summary=tk.StringVar();ttk.Label(body,textvariable=summary,wraplength=960).pack(anchor="w",pady=8)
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
    for label,fn in (("Game Bible",bible_window),("AI Asset Factory",ai_factory_window),("Hồ sơ nhân vật",character_window),("Đồng nhất nhân vật",consistency_window),("Quét Godot",integration_window),("Kiểm tra ảnh",quality_window)):
        ttk.Button(top,text=label,command=lambda fn=fn:guard(lambda:open_tool(fn))).pack(side="left",padx=3)
    pane=ttk.Frame(body);pane.pack(fill="both",expand=True,pady=8)
    table=ttk.Treeview(pane,columns=("category","cells","status","action"),show="tree headings",selectmode="extended")
    table.heading("#0",text="Sheet ID");table.column("#0",width=340)
    for key,title,w in (("category","Loại",150),("cells","Số ô",70),("status","Trạng thái",120),("action","Bước tiếp theo",140)):
        table.heading(key,text=title);table.column(key,width=w)
    scroll=ttk.Scrollbar(pane,command=table.yview);table.configure(yscrollcommand=scroll.set);scroll.pack(side="right",fill="y");table.pack(fill="both",expand=True)
    def refresh():
        data=production_state(reg);table.delete(*table.get_children())
        summary.set(" · ".join(f"{k}: {v}" for k,v in data["counts"].items()) or "Chưa có kế hoạch")
        for r in data["rows"]:table.insert("","end",iid=r["id"],text=r["id"],values=(r["category"],r["cells"],r["status"],r["action"]))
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
        ttk.Button(bar,text=label,command=lambda fn=fn:guard(fn)).pack(side="left",padx=4)
    ttk.Label(body,text="create: job mới · resume: lượt cũ · recover: ảnh đã tải · repair: ứng viên sửa · review: chờ duyệt").pack(anchor="w",pady=8)
    refresh()
