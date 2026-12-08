import tkinter as tk
from tkinter import ttk,messagebox
from src.factory.character import profiles
from src.factory.character_consistency import identity_plan,reference_identity_plan,ACTIONS

def consistency_window(app):
    data=profiles(app.registry)
    if not data:raise ValueError("Tạo hồ sơ nhân vật trước trong Character Studio")
    win=tk.Toplevel(app.root);win.title("Character Consistency");win.geometry("820x620");win.transient(app.root);win.grab_set()
    ttk.Label(win,text="Character Consistency",style="Title.TLabel").pack(pady=12)
    combo=ttk.Combobox(win,values=[p["name"] for p in data],state="readonly");combo.pack(fill="x",padx=14);combo.current(0)
    bar=ttk.Frame(win);bar.pack(fill="x",padx=14,pady=8)
    choices={}
    for i,a in enumerate(ACTIONS):
        v=tk.BooleanVar(value=a=="walk");choices[a]=v;ttk.Checkbutton(bar,text=a,variable=v).grid(row=i//4,column=i%4,sticky="w",padx=6,pady=5)
    portrait=tk.BooleanVar(value=True);ttk.Checkbutton(win,text="Chân dung 8 biểu cảm",variable=portrait).pack()
    frames=tk.IntVar(value=4);ttk.Label(win,text="Frame mỗi hướng").pack();ttk.Spinbox(win,from_=2,to=8,textvariable=frames,width=5).pack()
    result=tk.Text(win,height=13,wrap="word");result.pack(fill="both",expand=True,padx=14,pady=8)
    use_ref=tk.BooleanVar(value=app.provider.get()=="Muse")
    ttk.Checkbutton(win,text="Đính kèm ảnh nhân vật đã lưu (Muse)",variable=use_ref).pack()
    state={}
    def plan():
        args=(data[combo.current()],[a for a,v in choices.items() if v.get()],portrait.get(),frames.get())
        if use_ref.get():
            if app.provider.get()!="Muse":raise ValueError("Chọn Muse ở cửa sổ chính")
            return reference_identity_plan(app.registry,*args)
        return identity_plan(*args)
    def preview():
        state.clear();result.delete("1.0","end")
        try:
            sheets=plan();state["plan"]=sheets
            result.insert("1.0",f"{len(sheets)} atlas · {sum(len(s['cells']) for s in sheets)} ô\nRevision: {sheets[0]['identity_revision']}\n\n"+sheets[0]["style"]+"\n\n"+"\n".join(s["id"] for s in sheets))
        except Exception as e:result.insert("1.0",str(e))
    def save():
        try:
            sheets=plan()
            if sheets!=state.get("plan"):preview();return
            if messagebox.askyesno("Nhập kế hoạch","Chỉ lập kế hoạch, không gửi AI. Tiếp tục?",parent=win):
                app.registry.load_plan(sheets);app.refresh();win.destroy()
        except Exception as e:messagebox.showerror("Lỗi",str(e),parent=win)
    ttk.Button(win,text="Xem trước",command=preview).pack(pady=4);ttk.Button(win,text="Nhập kế hoạch",command=save).pack(pady=4);preview()
