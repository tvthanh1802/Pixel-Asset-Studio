"""Preview and manage category-specific reference images."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from PIL import Image, ImageTk

from src.ai.asset_factory import CATEGORIES
from src.ai.reference_studio import configure, settings, style_path, layout_image


def reference_window(parent, root, on_close=None):
    win = tk.Toplevel(parent)
    win.title("AI Reference Studio · Bright Cozy")
    win.geometry("720x540")
    win.transient(parent)
    win.grab_set()
    body = ttk.Frame(win, padding=14)
    body.pack(fill="both", expand=True)
    ttk.Label(body, text="Thư viện ảnh tham chiếu", style="Title.TLabel").pack(anchor="w")
    enabled = tk.BooleanVar(value=settings(root)["enabled"])
    category = tk.StringVar(value="item")
    size = tk.StringVar(value="4")
    bar = ttk.Frame(body)
    bar.pack(fill="x", pady=8)
    ttk.Checkbutton(bar, text="Tự chọn tham chiếu khi dùng Muse", variable=enabled).pack(side="left")
    ttk.Combobox(bar, textvariable=category, values=list(CATEGORIES), state="readonly", width=14).pack(side="left", padx=8)
    ttk.Combobox(bar, textvariable=size, values=["1","2","3","4","8"], state="readonly", width=4).pack(side="left")
    ttk.Label(bar, text="N×N").pack(side="left")
    panes = ttk.Frame(body)
    panes.pack(fill="both", expand=True)
    style_label = ttk.Label(panes, compound="top", text="Mẫu phong cách (không sao chép chủ thể)")
    guide_label = ttk.Label(panes, compound="top", text="Lưới kỹ thuật (không vẽ số hoặc đường lưới)")
    style_label.pack(side="left", expand=True)
    guide_label.pack(side="left", expand=True)
    status = tk.StringVar()
    ttk.Label(body, textvariable=status, wraplength=680).pack(anchor="w")
    def guarded(fn):
        try:fn()
        except Exception as exc:messagebox.showerror("Reference Studio", str(exc), parent=win)
    def refresh(*_):
        data = settings(root)
        kind = category.get()
        with Image.open(style_path(root,kind,data)) as im:
            art = im.convert("RGBA")
        art.thumbnail((320,330))
        n = int(size.get());w,h=CATEGORIES[kind]
        spec=dict(id="guide",category=kind,rows=n,cols=n,width=w,height=h,
                  cells=[{"name":"sample","path":f"assets/sprites/guide/{i}.png"} for i in range(n*n)])
        guide=layout_image(spec);guide.thumbnail((320,330))
        for label,im in ((style_label,art),(guide_label,guide)):
            label.image=ImageTk.PhotoImage(im);label.configure(image=label.image)
        status.set(("Ảnh riêng" if kind in data["custom"] else "Mẫu Bright Cozy mặc định")+" · "+kind)
    def select():
        p=filedialog.askopenfilename(parent=win,filetypes=[("Image","*.png *.jpg *.jpeg *.webp")])
        if p:
            configure(root,enabled.get(),category.get(),p);refresh()
    def reset():
        configure(root,enabled.get(),category.get());refresh()
    def close():
        configure(root,enabled.get());win.destroy();parent.grab_set()
        if on_close:on_close()
    buttons=ttk.Frame(body);buttons.pack(fill="x",pady=8)
    for label,fn in (("Nhập ảnh riêng",select),("Dùng mẫu mặc định",reset),("Lưu & đóng",close)):
        ttk.Button(buttons,text=label,command=lambda fn=fn:guarded(fn)).pack(side="left",padx=4)
    for var in (category,size):var.trace_add("write",lambda *_:guarded(refresh))
    win.protocol("WM_DELETE_WINDOW",lambda:guarded(close))
    guarded(refresh)
