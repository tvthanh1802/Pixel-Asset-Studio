"""Bright Cozy desktop theme."""
from tkinter import ttk
BG="#f0f3ee"
PANEL="#ffffff"
INK="#233b31"
MUTED="#60766a"
ACCENT="#367a58"
BORDER="#dbe5da"
STATES={"pending":"Chờ tạo","review":"Chờ duyệt","approved":"Đã duyệt","exported":"Đã xuất"}
def theme(root):
    root.configure(bg=BG)
    root.option_add("*Font",("Segoe UI",10))
    s=ttk.Style(root);s.theme_use("clam")
    s.configure(".",background=BG,foreground=INK,font=("Segoe UI",10))
    s.configure("Panel.TFrame",background=PANEL)
    s.configure("Panel.TLabel",background=PANEL,foreground=INK)
    s.configure("Muted.TLabel",background=PANEL,foreground=MUTED)
    s.configure("Title.TLabel",background=PANEL,foreground=INK,font=("Segoe UI",18,"bold"))
    s.configure("Metric.TLabel",background=PANEL,foreground=ACCENT,font=("Segoe UI",23,"bold"))
    s.configure("TButton",padding=(10,7),background=PANEL,bordercolor=BORDER)
    s.map("TButton",background=[("active","#e0eee1"),("disabled","#edf0eb")])
    s.configure("Primary.TButton",background=ACCENT,foreground="white")
    s.map("Primary.TButton",background=[("active","#286344"),("disabled","#9bb4a2")],foreground=[("disabled","#ffffff")])
    s.configure("Section.TButton",background="#e4ede3",foreground=INK,anchor="w",padding=(10,8),font=("Segoe UI",10,"bold"))
    s.configure("Nav.TButton",anchor="w",padding=(12,7),background=PANEL,borderwidth=0)
    s.configure("Treeview",background=PANEL,fieldbackground=PANEL,foreground=INK,rowheight=32,borderwidth=0)
    s.configure("Treeview.Heading",background="#e6eee5",foreground=INK,font=("Segoe UI",10,"bold"),padding=8)
    s.map("Treeview",background=[("selected","#cde5d1")],foreground=[("selected",INK)])
    s.configure("TNotebook",background=PANEL,borderwidth=0)
    s.configure("TNotebook.Tab",padding=(14,8))
    s.map("TNotebook.Tab",background=[("selected",PANEL),("!selected","#e6eee5")])
    s.configure("Horizontal.TProgressbar",background=ACCENT,troughcolor="#dce8dc")
