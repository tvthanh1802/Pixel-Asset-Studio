from tkinter import ttk, filedialog, messagebox
import tkinter as tk
from bridge_v30000 import export_catalog, export_addon

def bridge_window(app):
    win=tk.Toplevel(app.root);win.title("Godot Editor Bridge V30000");win.geometry("700x380")
    win.transient(app.root);win.grab_set()
    frame=ttk.Frame(win,padding=20);frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Godot Editor Bridge",style="Title.TLabel").pack(anchor="w")
    ttk.Label(frame,text="1. Xuất ZIP addon, giải nén vào thư mục gốc game.\n2. Bật Pixel Asset Bridge trong Project Settings → Plugins.\n3. Xuất catalog JSON, mở Pixel Assets dock → Load catalog.\n4. Tìm kiếm, lọc lỗi, bấm đúp asset để chuyển đến FileSystem.\n\nCatalog là ảnh chụp trạng thái tại thời điểm xuất, không tự đồng bộ.\nKhông ghi đè scene hay tài nguyên game.",wraplength=650,justify="left").pack(anchor="w",pady=16)
    def addon():
        p=filedialog.asksaveasfilename(parent=win,defaultextension=".zip",initialfile="pixel_asset_bridge.zip",filetypes=[("ZIP","*.zip")])
        if p:export_addon(p);messagebox.showinfo("Bridge","Đã xuất addon ZIP",parent=win)
    def data():
        game=app.choose_game()
        if not game:return
        p=filedialog.asksaveasfilename(parent=win,defaultextension=".json",initialfile="pixel_asset_catalog.json",filetypes=[("JSON","*.json")])
        if p:messagebox.showinfo("Bridge",f"Đã xuất {export_catalog(app.registry,game,p)} asset",parent=win)
    for label,fn in (("Xuất addon ZIP",addon),("Xuất catalog JSON",data)):
        ttk.Button(frame,text=label,command=lambda fn=fn:app.guard(fn)).pack(fill="x",pady=4)
