import tkinter as tk
from tkinter import ttk,messagebox
from src.factory.packs import library,save_entry,pack_plan,pack_summary,BUILDINGS,INTERIORS

def production_window(app):
    win=tk.Toplevel(app.root);win.title("Production Studio · Prompt & Asset Packs");win.geometry("900x680");win.transient(app.root);win.grab_set()
    tabs=ttk.Notebook(win);tabs.pack(fill="both",expand=True,padx=12,pady=12)
    lib=ttk.Frame(tabs,padding=12);plan=ttk.Frame(tabs,padding=12);packs=ttk.Frame(tabs,padding=12)
    tabs.add(lib,text="Prompt / Style");tabs.add(plan,text="Tạo asset pack");tabs.add(packs,text="Bộ asset đã lập")
    group=tk.StringVar(value="styles");name=tk.StringVar()
    ttk.Combobox(lib,textvariable=group,values=["styles","templates"],state="readonly").pack(fill="x")
    names=ttk.Combobox(lib,textvariable=name);names.pack(fill="x",pady=5)
    description=tk.Text(lib,height=12,wrap="word");description.pack(fill="both",expand=True)
    def read():
        values=library(app.registry.root)[group.get()]
        description.delete("1.0","end");description.insert("1.0",values.get(name.get(),""))
    def refill(*_):
        values=list(library(app.registry.root)[group.get()])
        names.configure(values=values);name.set(values[0] if values else "");read()
    def save():
        try:
            save_entry(app.registry.root,group.get(),name.get(),description.get("1.0","end").strip())
            names.configure(values=list(library(app.registry.root)[group.get()]));reload_choices()
            messagebox.showinfo("Đã lưu","Preset chỉ áp dụng khi lập pack mới.",parent=win)
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    group.trace_add("write",refill);names.bind("<<ComboboxSelected>>",lambda _:read())
    ttk.Button(lib,text="Lưu preset theo ID",command=save).pack(pady=8)
    pack=tk.StringVar(value="greenhaven");kind=tk.StringVar(value="seasonal");style=tk.StringVar(value="bright_cozy");template=tk.StringVar(value="seasonal")
    ttk.Label(plan,text="ID bộ asset (ASCII, tối đa 28 ký tự, ví dụ greenhaven)").pack(anchor="w")
    ttk.Entry(plan,textvariable=pack).pack(fill="x")
    ttk.Label(plan,text="Loại asset").pack(anchor="w",pady=(8,0))
    combo=ttk.Combobox(plan,textvariable=kind,values=["seasonal","building","interior","creature","vfx","ui"],state="readonly");combo.pack(fill="x")
    ttk.Label(plan,text="Style preset").pack(anchor="w");styles=ttk.Combobox(plan,textvariable=style,state="readonly");styles.pack(fill="x")
    ttk.Label(plan,text="Prompt template").pack(anchor="w");templates=ttk.Combobox(plan,textvariable=template,state="readonly");templates.pack(fill="x")
    def reload_choices():
        data=library(app.registry.root);styles.configure(values=list(data["styles"]));templates.configure(values=list(data["templates"]))
    ttk.Label(plan,text="Đối tượng (mỗi dòng một tên tiếng Anh)").pack(anchor="w",pady=(8,0))
    subjects=tk.Text(plan,height=6);subjects.pack(fill="both",expand=True)
    def defaults(*_):
        template.set(kind.get());subjects.delete("1.0","end")
        subjects.insert("1.0","\n".join({"seasonal":("oak","pine","fern","flower bed"),"building":BUILDINGS,"interior":INTERIORS,"creature":("slime","forest fox","crystal beetle","moth"),"vfx":("heal","aether burst","frost","spark"),"ui":("inventory icon","settings icon","quest icon","map icon")}[kind.get()]))
    combo.bind("<<ComboboxSelected>>",defaults)
    table=ttk.Treeview(packs,columns=("sheets","cells","pending","review","approved","exported"),show="tree headings")
    table.heading("#0",text="Pack ID");table.column("#0",width=160)
    for k in ("sheets","cells","pending","review","approved","exported"):table.heading(k,text=k);table.column(k,width=90,anchor="center")
    table.pack(fill="both",expand=True)
    def refresh():
        table.delete(*table.get_children())
        for k,v in pack_summary(app.registry).items():table.insert("","end",iid=k,text=k,values=[v[x] for x in ("sheets","cells","pending","review","approved","exported")])
    def get_plan():
        data=library(app.registry.root);return pack_plan(pack.get(),kind.get(),[s.strip() for s in subjects.get("1.0","end").splitlines() if s.strip()],data["styles"][style.get()],data["templates"][template.get()])
    def preview():
        try:
            from src.core.registry import prompt
            p=get_plan();popup=tk.Toplevel(win);popup.title("Prompt mẫu · "+p[0]["id"]);popup.geometry("650x440")
            t=tk.Text(popup,wrap="word");t.pack(fill="both",expand=True);t.insert("1.0",prompt(p[0]));t.configure(state="disabled")
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    def build():
        try:
            p=get_plan()
            if not messagebox.askyesno("Lập kế hoạch",f"{len(p)} sheet, {sum(len(s['cells']) for s in p)} ô. Không gửi yêu cầu AI ngay.",parent=win):return
            app.registry.load_plan(p);app.refresh();refresh();tabs.select(packs)
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    def show_pack():
        if table.selection():
            app.search.set("pack_"+table.selection()[0]+"_");app.filter.set("Tất cả");win.destroy()
    ttk.Button(plan,text="Xem prompt mẫu",command=preview).pack(pady=4)
    ttk.Button(plan,text="Lập kế hoạch pack",command=build,style="Primary.TButton").pack(pady=8)
    ttk.Button(packs,text="Mở pack trong thư viện",command=show_pack).pack(pady=8)
    reload_choices();refill();defaults();refresh()
