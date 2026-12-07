import json
import os
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from pathlib import Path
from PIL import Image, ImageTk
from studio import Registry, prompt, generate
from planner import catalog_plan, animation_plan, portrait_plan, tileset_plan, production_plan

class App:
    def __init__(self, root):
        self.root=root
        self.registry=Registry(Path(__file__).parent/"workspace")
        self.busy=False
        root.title("Pixel Asset Studio · Bright Cozy")
        root.geometry("1440x800")
        root.configure(bg="#e8eadc")
        style=ttk.Style();style.theme_use("clam")
        style.configure("TButton",padding=8)
        style.configure("Treeview",rowheight=30)
        header=ttk.Frame(root,padding=12);header.pack(fill="x")
        ttk.Label(header,text="PIXEL ASSET STUDIO",font=("Segoe UI",22,"bold")).pack(side="left")
        ttk.Label(header,text="PixelFantasy  /  Atlas production").pack(side="right")
        bar=ttk.Frame(root,padding=8);bar.pack(fill="x")
        for label,cmd in [("Nhập kế hoạch JSON",self.load),("Tạo ảnh đang chọn",self.one),("Chạy hàng đợi",self.batch),("Dừng sau ảnh hiện tại",self.stop),("Nhập ảnh có sẵn",self.ingest),("Duyệt atlas",self.approve),("Xuất Godot",self.export)]:
            ttk.Button(bar,text=label,command=cmd).pack(side="left",padx=3)
        tools=ttk.Frame(root,padding=8);tools.pack(fill="x")
        for label,cmd in [("Catalog tự động",self.catalog),("Catalog mở rộng",self.production),("Phiên bản mới",self.revision),("Sprite Animation",self.animation),("Character Portrait",self.portrait),("Tileset",self.tileset),("Chỉnh ô / QC",self.edit),("Xem animation",self.play),("Xuất metadata",self.metadata),("Xuất tất cả đã duyệt",self.export_all)]:
            ttk.Button(tools,text=label,command=cmd).pack(side="left",padx=3)
        self.search=tk.StringVar()
        ttk.Entry(tools,textvariable=self.search,width=15).pack(side="right")
        self.search.trace_add("write",lambda *_:self.refresh())
        pane=ttk.Panedwindow(root,orient="horizontal");pane.pack(fill="both",expand=True,padx=12)
        left=ttk.Frame(pane);right=ttk.Frame(pane);pane.add(left,weight=2);pane.add(right,weight=3)
        self.tree=ttk.Treeview(left,columns=("state","cells"),show="tree headings")
        self.tree.heading("#0",text="Sheet ID");self.tree.heading("state",text="Trạng thái");self.tree.heading("cells",text="Số ô")
        self.tree.column("#0",width=180);self.tree.column("state",width=100);self.tree.column("cells",width=55)
        self.tree.pack(fill="both",expand=True);self.tree.bind("<<TreeviewSelect>>",self.preview)
        self.text=tk.Text(right,height=12,wrap="word");self.text.pack(fill="x")
        ttk.Button(right,text="Sao chép prompt",command=self.copy).pack(anchor="w")
        self.image=ttk.Label(right);self.image.pack(fill="both",expand=True)
        self.status=tk.StringVar(value="Sẵn sàng")
        ttk.Label(root,textvariable=self.status,padding=12).pack(fill="x")
        self.refresh()
    def production(self):
        def run():
            plan=production_plan()
            self.registry.load_plan(plan);self.refresh()
            self.status.set(f"Catalog: {sum(len(x['cells']) for x in plan)} mục; chưa tạo ảnh")
        self.guard(run)
    def revision(self):
        def run():
            new=self.registry.revision(self.selected());self.refresh();self.tree.selection_set(new)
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
    def edit(self):
        def run():
            i=self.selected();row,spec=self.registry.get(i)
            if row["status"]!="review":raise ValueError("Cần ảnh ở trạng thái review")
            win=tk.Toplevel(self.root);win.title("Cell mapping / QC")
            paths=self.registry.cells(i)
            choices=ttk.Combobox(win,state="readonly",values=[f"{n+1}: {c['name']}" for n,c in enumerate(spec["cells"])],width=65);choices.pack();choices.current(0)
            image=ttk.Label(win);image.pack()
            report=tk.StringVar();ttk.Label(win,textvariable=report,wraplength=650).pack()
            crop=tk.StringVar();ttk.Label(win,text="Crop nguồn: x1,y1,x2,y2 (trống = ô mặc định)").pack();ttk.Entry(win,textvariable=crop,width=40).pack()
            bg=tk.BooleanVar();ttk.Checkbutton(win,text="Xóa nền viền gần màu góc trái",variable=bg).pack()
            def show(*_):
                with Image.open(paths[choices.current()]) as im:
                    im=im.resize((im.width*3,im.height*3),Image.Resampling.NEAREST);image.photo=ImageTk.PhotoImage(im);image.configure(image=image.photo)
                report.set("\n".join(self.registry.report(i)) or "Không phát hiện lỗi cơ bản")
            def apply():
                try:
                    box=tuple(map(int,crop.get().split(","))) if crop.get().strip() else None
                    self.registry.edit_cell(i,choices.current(),box,bg.get());show()
                except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
            choices.bind("<<ComboboxSelected>>",show);ttk.Button(win,text="Áp dụng từ atlas gốc",command=apply).pack();show()
        self.guard(run)
    def play(self):
        def run():
            i=self.selected();_,spec=self.registry.get(i)
            if spec.get("category")!="animation":raise ValueError("Chọn animation sheet")
            if not all(p.is_file() for p in self.registry.cells(i)):raise ValueError("Chưa có ảnh animation")
            win=tk.Toplevel(self.root);win.title("Animation preview")
            direction=ttk.Combobox(win,values=["down","left","right","up"],state="readonly");direction.pack();direction.current(0)
            image=ttk.Label(win);image.pack();paths=self.registry.cells(i);frame=0
            def tick():
                nonlocal frame
                if not win.winfo_exists():return
                with Image.open(paths[direction.current()*spec["cols"]+frame%spec["cols"]]) as im:
                    im=im.resize((im.width*5,im.height*5),Image.Resampling.NEAREST);image.photo=ImageTk.PhotoImage(im);image.configure(image=image.photo)
                frame+=1;win.after(1000//spec.get("fps",8),tick)
            tick()
        self.guard(run)
    def metadata(self):
        def run():
            i=self.selected();p=filedialog.asksaveasfilename(defaultextension=".json")
            if p:Path(p).write_text(json.dumps(self.registry.manifest(i),ensure_ascii=False,indent=2),encoding="utf-8")
        self.guard(run)
    def export_all(self):
        def run():
            p=filedialog.askdirectory()
            if not p:return
            for row in self.registry.rows():
                if row["status"]=="approved":self.registry.export(row["id"],p)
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
    def refresh(self):
        old=self.tree.selection()
        self.tree.delete(*self.tree.get_children())
        for r in self.registry.rows():
            spec=json.loads(r["spec"])
            if self.search.get().lower() not in (r["id"]+" "+r["status"]).lower():continue
            self.tree.insert("", "end",iid=r["id"],text=r["id"],values=(r["status"],len(spec["cells"])))
        if old and self.tree.exists(old[0]): self.tree.selection_set(old[0])
    def preview(self,*_):
        if not self.tree.selection():return
        r,s=self.registry.get(self.selected())
        self.text.delete("1.0","end");self.text.insert("1.0",prompt(s)+"\n\n"+str(r["error"] or ""))
        p=self.registry.root/"review"/r["id"]/"atlas.png"
        self.image.configure(image="")
        if p.exists():
            with Image.open(p) as im:
                im.thumbnail((600,440),Image.Resampling.NEAREST)
                self.photo=ImageTk.PhotoImage(im);self.image.configure(image=self.photo)
    def copy(self):
        if self.tree.selection():
            self.root.clipboard_clear();self.root.clipboard_append(prompt(self.registry.get(self.selected())[1]))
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
    def approve(self):
        def run():
            if messagebox.askyesno("Duyệt","Đã kiểm tra từng ô, đúng thứ tự, kích thước và quyền sử dụng?"):
                self.registry.approve(self.selected());self.refresh()
        self.guard(run)
    def export(self):
        def run():
            p=filedialog.askdirectory()
            if p:self.registry.export(self.selected(),p);self.refresh()
        self.guard(run)
    def one(self):
        self.guard(lambda:self.start([self.selected()]))
    def batch(self):
        self.guard(lambda:self.start([r["id"] for r in self.registry.rows() if r["status"]=="pending"]))
    def stop(self):
        self.stopping=True;self.status.set("Dừng sau ảnh hiện tại")
    def start(self,ids):
        ids=[i for i in ids if self.registry.get(i)[0]["status"]=="pending"]
        if not ids:return
        key=os.environ.get("MUSE_GATEWAY_KEY","")
        if not key:raise ValueError("Cấu hình MUSE_GATEWAY_KEY trong CMD trước khi chạy")
        if not messagebox.askyesno("Tạo ảnh",f"Gửi tối đa {len(ids)} yêu cầu Muse, tuần tự. Xác nhận quyền và hạn mức?"):return
        self.busy=True;self.stopping=False
        def worker():
            reg=Registry(self.registry.root)
            try:
                for i in ids:
                    if self.stopping:break
                    self.root.after(0,lambda i=i:self.status.set("Đang tạo "+i))
                    try:reg.ingest(i,generate(reg.get(i)[1],key))
                    except Exception as e:
                        reg.error(i,str(e));self.root.after(0,lambda:self.status.set("Dừng hàng đợi do lỗi; xem chi tiết sheet"));break
                    self.root.after(0,self.refresh)
            finally:
                reg.db.close();self.root.after(0,self.finished)
        threading.Thread(target=worker,daemon=True).start()
    def finished(self):
        self.busy=False;self.refresh();self.preview()
        if not self.status.get().startswith("Dừng"):self.status.set("Hoàn tất lượt chạy")
if __name__=="__main__":
    root=tk.Tk();App(root);root.mainloop()
