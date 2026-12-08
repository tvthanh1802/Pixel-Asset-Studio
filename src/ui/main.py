import json
import os
import sys
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from pathlib import Path
from PIL import Image, ImageTk
from src.core.registry import Registry, prompt
from src.ai.muse_tasks import generate_task, linked_task, TaskPaused, reset_failed
from src.ui.navigation import VERSION, command_palette
from src.quality.diagnostics import preflight
from src.ui.diagnostics import diagnostics_window
from src.ui.smoke import smoke_window
from src.ui.importer import import_window
from src.ui.atlas import atlas_import_window
from src.ui.readiness import readiness_window
from src.ui.preview import preview_window
from src.ui.ai_factory import ai_factory_window
from src.ui.game_bible import bible_window
from src.ui.catalog import suite_window
from src.ui.library import library_window
from src.ui.bridge import bridge_window
from src.ui.acceptance import acceptance_window
from src.ui.sheet_quality import quality_window
from src.ui.production import production_window as production_center_v7000
from src.ui.scheduler import production_window_v3000
from src.ui.integration import integration_window
from src.ui.animation import animation_window
from src.ui.prompt import prompt_window
from src.ui.verify import verify_window
from src.ui.release_readiness import production_center
from src.ui.consistency import consistency_window
from src.ui.slicer import slicer_window
from src.ui.workspace_audit import audit_window
from src.ui.batch_planner import factory_window
from src.ui.asset_index import unified_window
from src.ui.release_updates import release_center
from src.ui.release_bundle import release_window
from src.ui.design_director import director_window
from src.release.environment import studio_home, pixelfantasy_plan, probe
from src.ui.provider_assets import normalize_window,compare_window,export_report
from src.ai.provider_assets import provider_prompt
from src.ui.design_tools import design_window,dependency_window,atlas_dialog,map_composer
from src.ui.downloads import downloads_window,pixel_window
from src.processing.downloads import qc_project
from src.core.operations import Queue, catalog_page, snapshot, restore_snapshot
from src.core.pipeline import workspace_path, project_names, package_assets
from src.ui.packs import production_window
from src.ui.game import map_window, items_window
from src.ui.art import palette_window, layer_window
from src.factory.starter_plans import factory_plan, audit_project
from src.ai.providers import generate_comfy, prepare_workflow
from src.ui.visual import gallery, editor
from src.ui.vfx import vfx_window
from src.ui.advanced import character_window, world_window, timeline_window
from src.ui.theme import theme, BG, PANEL, INK, MUTED, STATES
from src.factory.planner import catalog_plan, animation_plan, portrait_plan, tileset_plan, production_plan

class App:
    def __init__(self, root):
        self.root=root
        self.base=studio_home()
        self.project="default"
        self.registry=Registry(workspace_path(self.base,self.project))
        Queue(self.registry).reconcile()
        self.page=0
        self.busy=False
        root.title(f"Pixel Asset Studio {VERSION} · Bright Cozy")
        root.geometry("1450x880")
        root.minsize(1000,680)
        theme(root)
        self.actions=[]
        self.provider=tk.StringVar(value="Muse");self.workflow=None;self.reference=None
        self.search=tk.StringVar();self.filter=tk.StringVar(value="Tất cả")
        self.status=tk.StringVar(value="Sẵn sàng")
        self.selection_title=tk.StringVar(value="Chọn một atlas")
        self.selection_detail=tk.StringVar(value="Nhập kế hoạch để bắt đầu.")
        self.task_detail=tk.StringVar(value="")
        shell=ttk.Frame(root,padding=16);shell.pack(fill="both",expand=True)
        shell.columnconfigure(1,weight=1);shell.rowconfigure(1,weight=1)
        header=ttk.Frame(shell,style="Panel.TFrame",padding=14);header.grid(row=0,column=0,columnspan=2,sticky="ew",pady=(0,12))
        brand=ttk.Frame(header,style="Panel.TFrame");brand.pack(side="left")
        ttk.Label(brand,text="Pixel Asset Studio",style="Title.TLabel").pack(anchor="w")
        ttk.Label(brand,text="AI ART PRODUCTION  /  CREATE · REVIEW · EXPORT",style="Muted.TLabel").pack(anchor="w")
        self.project_label=tk.StringVar(value=f"PixelFantasy · default · {VERSION}")
        ttk.Label(header,textvariable=self.project_label,style="Muted.TLabel").pack(side="right")
        nav_shell=ttk.Frame(shell,style="Sidebar.TFrame");nav_shell.grid(row=1,column=0,sticky="ns",padx=(0,12))
        canvas=tk.Canvas(nav_shell,bg="#152b39",highlightthickness=0,width=238)
        scroll=ttk.Scrollbar(nav_shell,orient="vertical",command=canvas.yview)
        canvas.configure(yscrollcommand=scroll.set);scroll.pack(side="right",fill="y");canvas.pack(side="left",fill="y",expand=True)
        nav=ttk.Frame(canvas,style="Sidebar.TFrame",padding=12)
        win=canvas.create_window(0,0,window=nav,anchor="nw")
        nav.bind("<Configure>",lambda e:canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>",lambda e:canvas.itemconfigure(win,width=e.width))
        groups=[]
        commands=[]
        def open_palette(event=None):
            if self.root.grab_current() is None:self.guard(lambda:command_palette(self,commands))
            return "break"
        root.bind("<Control-k>",open_palette)
        finder=ttk.Button(nav,text="Tìm chức năng · Ctrl+K",command=open_palette,style="Primary.TButton");finder.pack(fill="x",pady=3);self.actions.append(finder)
        ttk.Label(nav,text="WORKSPACE",style="Sidebar.TLabel",font=("Segoe UI",9,"bold")).pack(anchor="w",pady=(2,4))
        for label,cmd in [("Production Center",lambda:self.guard(lambda:production_center_v7000(self))),("Workspace Health",lambda:self.guard(lambda:audit_window(self))),("AI Asset Factory",lambda:self.guard(lambda:ai_factory_window(self))),("Kho mẫu Git",lambda:self.guard(lambda:ai_factory_window(self,True))),("VFX Studio",lambda:self.guard(lambda:vfx_window(self))),("Lượt sản xuất cũ",lambda:self.guard(lambda:factory_window(self))),("Unified Studio",lambda:self.guard(lambda:unified_window(self))),("Dashboard",self.dashboard),("Thư viện hình ảnh",self.gallery)]:
            commands.append((label,"Workspace",cmd))
            b=ttk.Button(nav,text=label,command=cmd,style="Nav.TButton",width=21);b.pack(fill="x",pady=3);self.actions.append(b)
        def group(title,items):
            body=ttk.Frame(nav,style="Sidebar.TFrame")
            expanded=tk.BooleanVar(value=False)
            def toggle():
                expanded.set(not expanded.get());update()
            def update():
                head.configure(text=("▾ " if expanded.get() else "▸ ")+title)
                if expanded.get():body.pack(fill="x",after=head)
                else:body.pack_forget()
            head=ttk.Button(nav,text=title,command=toggle,style="Section.TButton");head.pack(fill="x",pady=(7,2))
            for label,cmd in items:
                commands.append((label,title,cmd))
                b=ttk.Button(body,text=label,command=cmd,style="Nav.TButton",width=21);b.pack(fill="x",pady=1);self.actions.append(b)
            groups.append(body);update()
        group("01  KẾ HOẠCH",[("Production Center V7300",lambda:self.guard(lambda:production_center_v7000(self))),("Game Bible",lambda:self.guard(lambda:bible_window(self))),("Production Hub",lambda:self.guard(lambda:readiness_window(self))),("Production Self-test",lambda:self.guard(lambda:smoke_window(self))),("Production Diagnostics",lambda:self.guard(lambda:diagnostics_window(self))),("Production Suite",lambda:self.guard(lambda:suite_window(self))),("Báo cáo sản xuất",self.report),("Quản lý dự án",self.projects),("Sao lưu / khôi phục",self.backup),("Nhập JSON",self.load),("Catalog cơ bản",self.catalog),("Catalog mở rộng",self.production),("Factory catalog",self.factory),("PixelFantasy V10 pack",self.pixel_pack),("Production Studio",lambda:production_window(self)),("Asset Director",lambda:self.guard(lambda:director_window(self))),("Game Design → Asset",lambda:self.guard(lambda:design_window(self))),("Phiên bản mới",self.revision),("So sánh phiên bản",lambda:self.guard(lambda:compare_window(self,self.selected())))])
        group("02  CÔNG CỤ NÂNG CAO",[("Game Preview",lambda:self.guard(lambda:preview_window(self))),("Sprite Animation",self.animation),("Character Portrait",self.portrait),("Hồ sơ nhân vật",self.characters),("Character Consistency",lambda:self.guard(lambda:consistency_window(self))),("Ghép lớp nhân vật",lambda:layer_window(self)),("Tileset",self.tileset),("World Studio",self.world),("Map Composer",lambda:self.guard(lambda:map_composer(self))),("Item Database",lambda:items_window(self))])
        group("03  XỬ LÝ",[("Nhập Sprite Sheet",lambda:self.guard(lambda:atlas_import_window(self))),("Nhập asset từ Godot",lambda:self.guard(lambda:import_window(self))),("Asset Library",lambda:self.guard(lambda:library_window(self))),("Download Inbox",lambda:self.guard(lambda:downloads_window(self))),("Khôi phục ảnh đã tải",self.recover_result),("Muse Task · thử lại lỗi",self.retry_muse_task),("Nhập ảnh có sẵn",self.ingest),("Nhập sprite không đều",self.ingest_regions),("Pixel Art Prompt Lab",lambda:self.guard(lambda:prompt_window(self,self.selected()))),("Smart Grid Slicer",lambda:self.guard(lambda:slicer_window(self,self.selected()))),("Gallery",self.gallery),("Chỉnh ô / QC",self.edit),("Pixel Editor",lambda:self.guard(lambda:pixel_window(self,self.selected()))),("Smart Normalizer",lambda:self.guard(lambda:normalize_window(self,self.selected()))),("QC gần trùng",lambda:self.guard(lambda:export_report(self,"near"))),("QC toàn dự án",self.project_qc),("QC bảng màu dự án",self.palette_qc),("Bảng màu / Style QC",lambda:palette_window(self)),("Animation Timing",lambda:self.guard(lambda:animation_window(self,self.selected()))),("Xem animation",self.play)])
        group("04  XUẤT GAME",[("Godot Editor Bridge",lambda:self.guard(lambda:bridge_window(self))),("Asset Acceptance",lambda:self.guard(lambda:acceptance_window(self))),("Asset QA V6000",lambda:self.guard(lambda:quality_window(self))),("Production Control",lambda:self.guard(lambda:production_window_v3000(self))),("Godot Integration",lambda:self.guard(lambda:integration_window(self))),("Release Verifier",lambda:self.guard(lambda:verify_window(self))),("Production Gate",lambda:self.guard(lambda:production_center(self))),("Release Center",lambda:self.guard(lambda:release_center(self))),("Production Release",lambda:self.guard(lambda:release_window(self))),("Liên kết game Godot",self.link_game),("Kiểm tra dự án",self.audit),("Asset sẵn sàng",lambda:self.guard(lambda:export_report(self,"ready"))),("Asset Dependencies",lambda:self.guard(lambda:dependency_window(self))),("Texture Atlas Packer",lambda:self.guard(lambda:atlas_dialog(self))),("Đóng gói ZIP",self.package),("Xuất metadata",self.metadata),("Xuất tất cả đã duyệt",self.export_all)])
        main=ttk.Frame(shell);main.grid(row=1,column=1,sticky="nsew");main.rowconfigure(2,weight=1);main.columnconfigure(0,weight=1)
        metrics=ttk.Frame(main);metrics.grid(row=0,column=0,sticky="ew",pady=(0,12))
        self.metrics={}
        for col,(state,label) in enumerate((("pending","Chờ tạo"),("review","Chờ duyệt"),("approved","Đã duyệt"),("exported","Đã xuất"))):
            metrics.columnconfigure(col,weight=1,uniform="metric")
            card=ttk.Frame(metrics,style="Panel.TFrame",padding=12);card.grid(row=0,column=col,sticky="ew",padx=(0,8 if col<3 else 0))
            ttk.Label(card,text=label.upper(),style="Muted.TLabel").pack(anchor="w")
            value=tk.StringVar(value="0");self.metrics[state]=value
            ttk.Label(card,textvariable=value,style=state+".Metric.TLabel").pack(anchor="w",pady=(4,0))
        toolbar=ttk.Frame(main,style="Panel.TFrame",padding=10);toolbar.grid(row=1,column=0,sticky="ew",pady=(0,10))
        provider_bar=ttk.Frame(toolbar,style="Panel.TFrame");provider_bar.pack(side="bottom",fill="x",pady=(6,0))
        ttk.Label(provider_bar,text="NGUỒN TẠO ẢNH  ·  Muse Task API / ComfyUI",style="Muted.TLabel").pack(side="left")
        for label,cmd,sty in [("Tạo ảnh đang chọn",self.one,"Primary.TButton"),("Chạy hàng đợi",self.batch,"TButton"),("Tiếp tục",self.resume,"TButton"),("Tạm dừng",self.stop,"Danger.TButton")]:
            b=ttk.Button(toolbar,text=label,command=cmd,style=sty);b.pack(side="left",padx=(0,6))
            if cmd==self.stop:self.stop_button=b
            else:self.actions.append(b)
        self.provider_select=ttk.Combobox(provider_bar,textvariable=self.provider,values=["Muse","ComfyUI"],state="readonly",width=9);self.provider_select.pack(side="right")
        b=ttk.Button(provider_bar,text="Workflow",command=self.select_workflow);b.pack(side="right");self.actions.append(b)
        b=ttk.Button(provider_bar,text="Ảnh tham chiếu",command=self.select_reference);b.pack(side="right");self.actions.append(b)
        b=ttk.Button(provider_bar,text="Test kết nối",command=lambda:self.guard(lambda:messagebox.showinfo("Local services","\n".join(f"{k}: {v}" for k,v in probe().items()))));b.pack(side="right");self.actions.append(b)
        pane=ttk.Panedwindow(main,orient="horizontal");pane.grid(row=2,column=0,sticky="nsew")
        left=ttk.Frame(pane,style="Panel.TFrame",padding=10);right=ttk.Frame(pane,style="Panel.TFrame",padding=12);pane.add(left,weight=2);pane.add(right,weight=3)
        ttk.Label(left,text="Thư viện atlas",style="Title.TLabel").pack(anchor="w",pady=(0,8))
        filters=ttk.Frame(left,style="Panel.TFrame");filters.pack(fill="x",pady=(0,8))
        ttk.Entry(filters,textvariable=self.search,width=14).pack(side="left",fill="x",expand=True)
        ttk.Combobox(filters,textvariable=self.filter,state="readonly",values=["Tất cả",*STATES.values()],width=11).pack(side="left",padx=(6,0))
        table=ttk.Frame(left,style="Panel.TFrame");table.pack(fill="both",expand=True)
        self.tree=ttk.Treeview(table,columns=("state","cells"),show="tree headings",selectmode="browse")
        self.tree.heading("#0",text="Sheet ID");self.tree.heading("state",text="Trạng thái");self.tree.heading("cells",text="Ô")
        self.tree.column("#0",width=170,minwidth=100);self.tree.column("state",width=95,minwidth=80);self.tree.column("cells",width=42,stretch=False,anchor="center")
        scroll=ttk.Scrollbar(table,command=self.tree.yview);self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right",fill="y");self.tree.pack(side="left",fill="both",expand=True)
        pager=ttk.Frame(left);pager.pack(fill="x",pady=4)
        self.page_label=tk.StringVar();ttk.Button(pager,text="‹",command=lambda:self.turn_page(-1)).pack(side="left");ttk.Label(pager,textvariable=self.page_label).pack(side="left",expand=True);ttk.Button(pager,text="›",command=lambda:self.turn_page(1)).pack(side="right")
        for state,color in (("pending","#8b6d35"),("review","#916e35"),("approved","#367a58"),("exported","#356b86")):self.tree.tag_configure(state,foreground=color)
        self.tree.bind("<<TreeviewSelect>>",self.preview)
        ttk.Label(right,textvariable=self.selection_title,style="Title.TLabel").pack(anchor="w")
        ttk.Label(right,textvariable=self.selection_detail,style="Muted.TLabel").pack(anchor="w",pady=(3,10))
        taskbar=ttk.Frame(right,style="Panel.TFrame");taskbar.pack(fill="x",pady=(0,8))
        ttk.Label(taskbar,textvariable=self.task_detail,style="Muted.TLabel",wraplength=350).pack(side="left",fill="x",expand=True)
        ttk.Button(taskbar,text="Copy ID",command=self.copy_task).pack(side="right")
        tabs=ttk.Notebook(right);tabs.pack(fill="both",expand=True)
        preview=ttk.Frame(tabs,style="Panel.TFrame",padding=8);prompt_tab=ttk.Frame(tabs,style="Panel.TFrame",padding=8);mapping=ttk.Frame(tabs,style="Panel.TFrame",padding=8)
        tabs.add(preview,text="Xem atlas");tabs.add(prompt_tab,text="Prompt");tabs.add(mapping,text="Vị trí & file")
        preview.pack_propagate(False)
        self.image=ttk.Label(preview,text="Chưa có ảnh · chọn atlas để xem",style="Muted.TLabel",anchor="center");self.image.place(relx=0,rely=0,relwidth=1,relheight=1)
        self.image.bind("<Configure>",self.schedule_preview)
        self.text=tk.Text(prompt_tab,wrap="word",background=PANEL,foreground=INK,relief="flat",padx=8,pady=8);self.text.pack(fill="both",expand=True)
        ttk.Button(prompt_tab,text="Sao chép prompt",command=self.copy).pack(anchor="e",pady=(8,0))
        self.mapping=tk.Text(mapping,wrap="word",background=PANEL,foreground=INK,relief="flat",padx=8,pady=8);self.mapping.pack(fill="both",expand=True)
        bottom=ttk.Frame(right,style="Panel.TFrame");bottom.pack(fill="x",pady=(10,0))
        self.approve_button=ttk.Button(bottom,text="Duyệt atlas",command=self.approve);self.approve_button.pack(side="left")
        self.export_button=ttk.Button(bottom,text="Xuất Godot",command=self.export,style="Primary.TButton");self.export_button.pack(side="right")
        footer=ttk.Frame(shell,padding=(0,8));footer.grid(row=2,column=0,columnspan=2,sticky="ew")
        ttk.Label(footer,textvariable=self.status).pack(side="left")
        self.batch_label=tk.StringVar(value="")
        ttk.Label(footer,textvariable=self.batch_label).pack(side="right",padx=8)
        self.progress=ttk.Progressbar(footer,mode="determinate",length=160);self.progress.pack(side="right")
        self.provider.trace_add("write",lambda *_:self.preview());self.search.trace_add("write",lambda *_:self.reset_page());self.filter.trace_add("write",lambda *_:self.reset_page())
        root.protocol("WM_DELETE_WINDOW",self.close)
        self.refresh()
    def close(self):
        if self.busy:
            messagebox.showinfo("Đang tạo ảnh","Bấm Tạm dừng và chờ theo dõi kết thúc. Với Muse, Task ID được lưu để tiếp tục sau.");return
        self.registry.db.close();self.root.destroy()
    def schedule_preview(self,*_):
        if getattr(self,"preview_timer",None):self.root.after_cancel(self.preview_timer)
        self.preview_timer=self.root.after(120,self.resize_preview)
    def resize_preview(self,*_):
        self.preview_timer=None
        if getattr(self,"preview_path",None):
            with Image.open(self.preview_path) as im:
                im.thumbnail((max(1,self.image.winfo_width()-12),max(1,self.image.winfo_height()-12)),Image.Resampling.NEAREST)
                self.photo=ImageTk.PhotoImage(im);self.image.configure(image=self.photo,text="")
    def update_controls(self):
        for b in self.actions:b.configure(state="disabled" if self.busy else "normal")
        self.stop_button.configure(state="normal" if self.busy else "disabled")
        self.provider_select.configure(state="disabled" if self.busy else "readonly")
        state=self.registry.get(self.selected())[0]["status"] if self.tree.selection() else ""
        self.approve_button.configure(state="normal" if state=="review" and not self.busy else "disabled")
        self.export_button.configure(state="normal" if state=="approved" and not self.busy else "disabled")
    def report(self):
        def run():
            from src.processing.map_tools import production_report
            p=filedialog.asksaveasfilename(defaultextension=".json")
            if p:
                result=production_report(self.registry);Path(p).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
                messagebox.showinfo("Báo cáo","Đã xuất tiến độ, lịch sử, QC và palette.")
        self.guard(run)
    def palette_qc(self):
        def run():
            from src.processing.design_tools import palette_audit
            report=palette_audit(self.registry)
            valid=[r for r in report if "match_percent" in r]
            messagebox.showinfo("Palette QC",f"{len(valid)} sheet · {sum(r['match_percent']<80 for r in valid)} dưới 80% (tham khảo)")
            p=filedialog.asksaveasfilename(defaultextension=".json")
            if p:Path(p).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
        self.guard(run)
    def project_qc(self):
        def run():
            report=qc_project(self.registry)
            messagebox.showinfo("QC",f"{report['checked']} ô · {len(report['errors'])} lỗi · {len(report['warnings'])} cảnh báo")
            p=filedialog.asksaveasfilename(defaultextension=".json")
            if p:Path(p).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
        self.guard(run)
    def dashboard(self):
        def run():
            from src.ui.operations import dashboard_window
            dashboard_window(self)
        self.guard(run)
    def backup(self):
        def run():
            if messagebox.askyesno("Workspace","Có = sao lưu; Không = khôi phục vào workspace mới",parent=self.root):
                p=filedialog.asksaveasfilename(defaultextension=".zip",filetypes=[("ZIP","*.zip")])
                if p:messagebox.showinfo("Sao lưu",f"Đã sao lưu {snapshot(self.registry,p)} file")
            else:
                p=filedialog.askopenfilename(filetypes=[("ZIP","*.zip")])
                if not p:return
                name=simpledialog.askstring("Khôi phục","ID workspace mới (không phải default)",parent=self.root)
                if name:
                    if name=="default":raise ValueError("Chọn ID mới")
                    restore_snapshot(p,workspace_path(self.base,name));messagebox.showinfo("Khôi phục","Đã tạo workspace. Mở trong Quản lý dự án.")
        self.guard(run)
    def projects(self):
        def run():
            win=tk.Toplevel(self.root);win.title("Project Manager");win.geometry("500x220");win.transient(self.root);win.grab_set()
            ttk.Label(win,text="Chọn hoặc nhập ID workspace mới (ASCII)").pack(pady=12)
            choice=ttk.Combobox(win,values=project_names(self.base));choice.set(self.project);choice.pack(fill="x",padx=16)
            def switch():
                try:
                    name=choice.get().strip()
                    if name==self.project:win.destroy();return
                    if not messagebox.askyesno("Chuyển workspace","Dữ liệu dự án hiện tại vẫn được giữ. Tiếp tục?",parent=win):return
                    new=Registry(workspace_path(self.base,name))
                    self.registry.db.close();self.registry=new;self.project=name;self.workflow=None;self.reference=None;Queue(new).reconcile()
                    self.project_label.set(name+" · "+VERSION);self.search.set("");self.filter.set("Tất cả");self.refresh();win.destroy()
                except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
            ttk.Button(win,text="Mở / tạo workspace",command=switch).pack(pady=12)
        self.guard(run)
    def package(self):
        def run():
            from src.factory.packs import pack_summary
            pack=simpledialog.askstring("Asset package","ID pack (để trống = tất cả asset đã duyệt/xuất)",parent=self.root)
            if pack is None:return
            pack=pack.strip()
            if pack and pack not in pack_summary(self.registry):raise ValueError("Không tìm thấy pack")
            dest=filedialog.asksaveasfilename(defaultextension=".zip",filetypes=[("ZIP","*.zip")])
            if dest:
                report=package_assets(self.registry,dest,pack or None)
                messagebox.showinfo("Đã đóng gói",f"{len(report['sheets'])} sheet · {len(report['files'])} file")
        self.guard(run)
    def factory(self):
        def run():
            plan=factory_plan()
            if not messagebox.askyesno("Factory",f"Lập {len(plan)} sheet, {sum(len(s['cells']) for s in plan)} asset/frame? Chưa gửi yêu cầu tạo ảnh."):return
            self.registry.load_plan(plan);self.refresh()
        self.guard(run)
    def audit(self):
        def run():
            p=filedialog.askdirectory()
            if not p:return
            report=audit_project(self.registry,p)
            messagebox.showinfo("Kiểm tra",f"Có: {report['existing']} | Thiếu: {report['missing']} | Xung đột: {report['conflicts']}")
            dest=filedialog.asksaveasfilename(defaultextension=".json")
            if dest:Path(dest).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
        self.guard(run)
    def link_game(self):
        def run():
            from src.core.game_data import atomic_json
            p=filedialog.askdirectory()
            if not p:return
            root=Path(p).resolve()
            if not (root/"project.godot").is_file():raise ValueError("Chọn thư mục PixelFantasy có project.godot")
            atomic_json(self.registry.root/"game-link.json",{"root":str(root)})
            self.status.set("Đã liên kết: "+str(root))
        self.guard(run)
    def choose_game(self):
        link=self.registry.root/"game-link.json"
        if link.exists():
            p=json.loads(link.read_text(encoding="utf-8"))["root"]
            if (Path(p)/"project.godot").is_file() and messagebox.askyesno("Godot","Dùng dự án đã liên kết?\n"+p):return p
        return filedialog.askdirectory()
    def select_reference(self):
        def run():
            value=simpledialog.askstring("ComfyUI reference","Tên PNG/JPEG/WebP đã đặt trong thư mục input của ComfyUI. Workflow cần LoadImage.image = {{REFERENCE}}. Để trống để bỏ tham chiếu.",initialvalue=self.reference or "",parent=self.root)
            if value is not None:self.reference=value.strip() or None
        self.guard(run)
    def select_workflow(self):
        def run():
            p=filedialog.askopenfilename(filetypes=[("ComfyUI API JSON","*.json")])
            if p:self.workflow=json.loads(Path(p).read_text(encoding="utf-8"));self.status.set("Đã chọn workflow ComfyUI")
        self.guard(run)
    def production(self):
        def run():
            plan=production_plan()
            self.registry.load_plan(plan);self.refresh()
            self.status.set(f"Catalog: {sum(len(x['cells']) for x in plan)} mục; chưa tạo ảnh")
        self.guard(run)
    def revision(self):
        def run():
            new=self.registry.revision(self.selected());self.search.set(new);self.filter.set("Tất cả");self.refresh();self.tree.selection_set(new)
        self.guard(run)
    def catalog(self):
        def run():
            group=simpledialog.askstring("Catalog","all / items / farming / nature / tools",initialvalue="all")
            if group:
                plan=catalog_plan(group)
                if not plan:raise ValueError("Nhóm không hợp lệ")
                self.registry.load_plan(plan);self.refresh()
                self.status.set(f"Đã lập kế hoạch {sum(len(s['cells']) for s in plan)} asset")
        self.guard(run)
    def animation(self):
        def run():
            name=simpledialog.askstring("Animation","Tên và mô tả nhân vật")
            if not name:return
            act=simpledialog.askstring("Animation","Hành động",initialvalue="walk")
            if act:self.registry.load_plan(animation_plan(name,act));self.refresh()
        self.guard(run)
    def portrait(self):
        def run():
            name=simpledialog.askstring("Portrait","Tên NPC")
            if not name:return
            desc=simpledialog.askstring("Portrait","Miêu tả khuôn mặt, tóc và trang phục")
            if desc:self.registry.load_plan(portrait_plan(name,desc));self.refresh()
        self.guard(run)
    def tileset(self):
        def run():
            name=simpledialog.askstring("Tileset","Địa hình, ví dụ grass to dirt")
            if name:self.registry.load_plan(tileset_plan(name));self.refresh()
        self.guard(run)
    def gallery(self):
        self.guard(lambda:gallery(self))
    def edit(self):
        self.guard(lambda:editor(self,self.selected()))
    def characters(self):
        self.guard(lambda:character_window(self))
    def world(self):
        self.guard(lambda:map_window(self,self.selected()))
    def play(self):
        self.guard(lambda:timeline_window(self,self.selected()))
    def metadata(self):
        def run():
            i=self.selected();p=filedialog.asksaveasfilename(defaultextension=".json")
            if p:Path(p).write_text(json.dumps(self.registry.manifest(i),ensure_ascii=False,indent=2),encoding="utf-8")
        self.guard(run)
    def pixel_pack(self):
        def run():
            plan=pixelfantasy_plan()
            if messagebox.askyesno("PixelFantasy",f"Thêm {len(plan)} atlas, {sum(len(x['cells']) for x in plan)} ô vào kế hoạch? Không tự tạo ảnh."):
                self.registry.load_plan(plan);self.refresh()
        self.guard(run)
    def export_all(self):
        def run():
            p=self.choose_game()
            if not p:return
            ids=[row["id"] for row in self.registry.rows() if row["status"]=="approved"]
            for sid in ids:self.registry.export_preflight(sid,p)
            for sid in ids:self.registry.export(sid,p)
            self.refresh()
        self.guard(run)
    def selected(self):
        s=self.tree.selection()
        if not s: raise ValueError("Chọn một sheet")
        return s[0]
    def guard(self,fn):
        if self.busy: return messagebox.showinfo("Đang chạy","Chờ hoặc dừng hàng đợi trước")
        try: fn()
        except Exception as e: messagebox.showerror("Lỗi",str(e))
    def reset_page(self):
        self.page=0;self.refresh()
    def turn_page(self,delta):
        self.page+=delta;self.refresh()
    def refresh(self):
        old=self.tree.selection()
        self.tree.delete(*self.tree.get_children())
        stats=self.registry.stats()
        for state,value in self.metrics.items():value.set(str(stats.get(state,(0,0))[1]))
        state=next((k for k,v in STATES.items() if v==self.filter.get()),None)
        rows,self.page,pages,total=catalog_page(self.registry,self.search.get(),state,self.page)
        self.page_label.set(f"{total} sheet · {self.page+1}/{pages}")
        for r,count in rows:
            self.tree.insert("", "end",iid=r["id"],text=r["id"],values=(STATES.get(r["status"],r["status"]),count),tags=(r["status"],))
        if old and self.tree.exists(old[0]):self.tree.selection_set(old[0])
        elif self.tree.get_children():self.tree.selection_set(self.tree.get_children()[0])
        self.preview()
    def preview(self,*_):
        self.preview_path=None
        if getattr(self,"preview_timer",None):self.root.after_cancel(self.preview_timer);self.preview_timer=None
        self.image.configure(image="",text="Chưa có ảnh")
        self.text.delete("1.0","end");self.mapping.delete("1.0","end")
        if not self.tree.selection():
            self.task_detail.set("");self.selection_title.set("Chọn một atlas");self.selection_detail.set("Nhập kế hoạch để bắt đầu.");self.update_controls();return
        r,s=self.registry.get(self.selected())
        self.selection_title.set(r["id"])
        link=linked_task(self.registry,r["id"])
        task_info=f" · Muse: {link['state']}" if link else ""
        self.selection_detail.set(f"{STATES.get(r['status'],r['status'])}  ·  {s['cols']} × {s['rows']} ô  ·  {s['width']} × {s['height']} px{task_info}")
        self.task_detail.set((link['task_id'] or 'Chưa xác nhận ID · kiểm tra Activity') if link else 'Chưa có tác vụ Muse')
        self.text.insert("1.0",provider_prompt(s,self.provider.get())+"\n\n"+str(r["error"] or ""))
        self.mapping.insert("1.0","\n\n".join(f"Hàng {i//s['cols']+1}, cột {i%s['cols']+1} · {c['name']}\nres://{c['path']}" for i,c in enumerate(s["cells"])))
        p=self.registry.root/"review"/r["id"]/"atlas.png"
        if p.exists() and r["status"]!="pending":
            self.preview_path=p;self.resize_preview()
        self.update_controls()
    def copy_task(self):
        if self.tree.selection():
            link=linked_task(self.registry,self.selected())
            if link and link["task_id"]:
                self.root.clipboard_clear();self.root.clipboard_append(link["task_id"])
    def copy(self):
        if self.tree.selection():
            self.root.clipboard_clear();self.root.clipboard_append(provider_prompt(self.registry.get(self.selected())[1],self.provider.get()))
    def load(self):
        def run():
            p=filedialog.askopenfilename(filetypes=[("JSON","*.json")])
            if p:self.registry.load_plan(json.loads(Path(p).read_text(encoding="utf-8")));self.refresh()
        self.guard(run)
    def ingest(self):
        def run():
            i=self.selected();p=filedialog.askopenfilename(filetypes=[("Images","*.png *.webp *.jpg *.jpeg")])
            if p:self.registry.ingest(i,Path(p).read_bytes());self.refresh();self.preview()
        self.guard(run)
    def retry_muse_task(self):
        def run():
            sid=self.selected();link=linked_task(self.registry,sid)
            if not link or not link["task_id"]:raise ValueError("Không có Task ID; kiểm tra Activity và nhập ảnh thủ công nếu đã tạo.")
            if not messagebox.askyesno("Muse Task",f"{link['task_id']}\nChỉ chuẩn bị thử lại nếu Gateway xác nhận failed/cancelled. Kiểm tra hạn mức và kết quả trước khi tiếp tục?",parent=self.root):return
            key=os.environ.get("MUSE_GATEWAY_KEY","")
            self.busy=True;self.update_controls()
            workspace=self.registry.root
            def worker():
                reg=None
                try:
                    reg=Registry(workspace);reset_failed(reg,sid,key)
                    self.root.after(0,lambda:messagebox.showinfo("Muse Task","Đã xác nhận tác vụ cũ kết thúc lỗi. Chọn Tiếp tục hoặc Tạo ảnh để gửi yêu cầu mới."))
                except Exception as exc:
                    self.root.after(0,lambda msg=str(exc):messagebox.showerror("Muse Task",msg))
                finally:
                    if reg is not None:reg.db.close()
                    self.root.after(0,self.finished)
            threading.Thread(target=worker,daemon=True).start()
        self.guard(run)
    def recover_result(self):
        def run():
            import io
            from src.ai.recovery import get_result,ingest_saved
            from src.processing.image_tools import detect_regions
            i=self.selected();raw,fmt=get_result(self.registry,i)
            choice=messagebox.askyesnocancel("Ảnh đã tải","Có: tách lại theo lưới đã định. Không: lưu ảnh gốc để sửa hoặc nhập thủ công. Hủy: không làm gì.",parent=self.root)
            if choice is None:return
            if choice:
                try:ingest_saved(self.registry,i)
                except ValueError as exc:
                    with Image.open(io.BytesIO(raw)) as im:regions=detect_regions(im)
                    _,spec=self.registry.get(i)
                    if len(regions)!=len(spec["cells"]):raise ValueError(str(exc)+"; dùng Không để lưu ảnh gốc rồi sửa.")
                    if not messagebox.askyesno("Vùng sprite",f"Phát hiện {len(regions)} vùng, dùng theo thứ tự trên xuống, trái sang phải? Kiểm tra mapping sau khi nhập.",parent=self.root):return
                    ingest_saved(self.registry,i,regions)
                self.refresh();self.preview()
            else:
                ext={"PNG":".png","JPEG":".jpg","WEBP":".webp"}[fmt]
                path=filedialog.asksaveasfilename(parent=self.root,defaultextension=ext,initialfile=i+ext)
                if path:
                    with Path(path).open("xb") as f:f.write(raw)
        self.guard(run)
    def ingest_regions(self):
        def run():
            from src.processing.image_tools import detect_regions
            import io
            i=self.selected();row,spec=self.registry.get(i)
            if row["status"]!="pending":raise ValueError("Chọn sheet đang chờ tạo")
            p=filedialog.askopenfilename(filetypes=[("Transparent PNG","*.png")])
            if not p:return
            raw=Path(p).read_bytes()
            with Image.open(io.BytesIO(raw)) as im:regions=detect_regions(im)
            if len(regions)!=len(spec["cells"]):raise ValueError(f"Phát hiện {len(regions)} vùng; cần {len(spec['cells'])}. Hãy chỉnh ảnh trước.")
            if messagebox.askyesno("Nhập sprite",f"Phát hiện {len(regions)} vùng theo thứ tự y rồi x. Kiểm tra mapping sau khi nhập; chỉ dùng sprite tách rời. Tiếp tục?"):
                self.registry.ingest(i,raw,regions);self.refresh();self.preview()
        self.guard(run)
    def approve(self):
        def run():
            if messagebox.askyesno("Duyệt","Đã kiểm tra từng ô, đúng thứ tự, kích thước và quyền sử dụng?"):
                self.registry.approve(self.selected());self.refresh()
        self.guard(run)
    def export(self):
        def run():
            p=self.choose_game()
            if p:self.registry.export(self.selected(),p);self.refresh()
        self.guard(run)
    def one(self):
        self.guard(lambda:self.start([self.selected()]))
    def batch(self):
        def run():
            ids=[i for i in self.tree.get_children() if self.registry.get(i)[0]["status"]=="pending"]
            if not ids:return
            n=simpledialog.askinteger("Hàng đợi","Số sheet muốn tạo trên trang đang hiển thị:",initialvalue=min(10,len(ids)),minvalue=1,maxvalue=len(ids),parent=self.root)
            if n:self.start(ids[:n])
        self.guard(run)
    def stop(self):
        self.stopping=True;self.status.set("Dừng theo dõi Muse; ComfyUI chờ ảnh hiện tại")
    def resume(self):
        def run():
            q=Queue(self.registry);q.reconcile();b=q.latest()
            if not b:raise ValueError("Chưa có lượt chạy")
            ids=q.remaining(b["id"])
            if not ids:raise ValueError("Lượt chạy đã hoàn thành")
            if not messagebox.askyesno("Tiếp tục","Muse: tiếp tục theo dõi Task ID đã lưu, không gửi lại. Job cũ chưa có ID hoặc ComfyUI: kiểm tra provider trước khi tiếp tục. Bạn xác nhận?",parent=self.root):return
            self.provider.set(b["provider"]);self.start(ids,b["id"])
        self.guard(run)
    def start(self,ids,batch=None):
        ids=[i for i in ids if self.registry.get(i)[0]["status"]=="pending"]
        if not ids:return
        key=os.environ.get("MUSE_GATEWAY_KEY","")
        provider=self.provider.get();workflow=self.workflow;reference=self.reference
        readiness=preflight(self.registry,provider,ids,workflow,reference,bool(key))
        if not readiness["passed"]:
            raise ValueError("Kiểm tra trước khi chạy:\n"+"\n".join(readiness["issues"][:15]))
        if not messagebox.askyesno("Tạo ảnh",f"Xử lý tối đa {len(ids)} sheet {provider}, tuần tự. Task Muse đã lưu chỉ được theo dõi. Xác nhận quyền và hạn mức?"):return
        batch=batch or Queue(self.registry).create(ids,provider)
        self.busy=True;self.stopping=False;self.update_controls();self.progress.configure(maximum=len(ids),value=0);self.batch_label.set(f"0/{len(ids)}")
        def worker():
            reg=None
            try:
                reg=Registry(self.registry.root);q=Queue(reg)
                for n,i in enumerate(ids,1):
                    if self.stopping:break
                    if not q.begin(batch,i):continue
                    self.root.after(0,lambda i=i:self.status.set("Đang tạo "+i))
                    try:
                        from src.ai.recovery import save_result,ingest_saved
                        if provider=="ComfyUI":
                            raw=generate_comfy(reg.get(i)[1],workflow,reference=reference)
                            save_result(reg,i,raw)
                        else:
                            generate_task(reg,i,key,stop=lambda:self.stopping,
                                          progress=lambda state:self.root.after(0,lambda state=state,i=i:self.status.set(f"Muse · {state} · {i}")))
                        ingest_saved(reg,i)
                    except TaskPaused:
                        q.finish(batch,i,"Paused; continue existing Muse task")
                        self.root.after(0,lambda:self.status.set("Dừng theo dõi · Tiếp tục để nhận ảnh"))
                        break
                    except Exception as e:
                        q.finish(batch,i,str(e));reg.error(i,str(e));self.root.after(0,lambda:self.status.set("Dừng hàng đợi do lỗi; xem chi tiết sheet"));break
                    q.finish(batch,i);self.root.after(0,lambda n=n:self.batch_progress(n,len(ids)));self.root.after(0,self.refresh)
            except Exception:
                self.root.after(0,lambda:self.status.set("Dừng: lỗi lưu tiến trình; kiểm tra lịch sử"))
            finally:
                if reg is not None:reg.db.close()
                self.root.after(0,self.finished)
        threading.Thread(target=worker,daemon=True).start()
    def batch_progress(self,n,total):
        self.progress.configure(value=n);self.batch_label.set(f"{n}/{total}")
    def finished(self):
        self.busy=False;self.progress.stop();self.refresh();self.preview()
        if not self.status.get().startswith("Dừng"):self.status.set("Hoàn tất lượt chạy")
def main():
    root=tk.Tk()
    from src.core.operations import instance_lock
    base=studio_home()
    try:
        with instance_lock(base/".studio.lock"):
            App(root);root.mainloop()
    except BlockingIOError:
        messagebox.showerror("Pixel Asset Studio","Tool đang mở trong một cửa sổ khác.");root.destroy()

if __name__=="__main__":
    main()
