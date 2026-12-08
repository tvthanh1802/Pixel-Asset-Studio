"""Modern desktop dashboard with a compact navy sidebar and accessible light cards."""
from tkinter import ttk
BG="#edf2f7"
PANEL="#ffffff"
INK="#172e3c"
MUTED="#526775"
ACCENT="#137c72"
BORDER="#d8e2e9"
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
    s.configure("Metric.TLabel",background=PANEL,foreground=ACCENT,font=("Segoe UI",25,"bold"))
    for state,color in (("pending","#946214"),("review","#305c9e"),("approved","#137c72"),("exported","#5c4d9d")):
        s.configure(state+".Metric.TLabel",background=PANEL,foreground=color,font=("Segoe UI",25,"bold"))
    s.configure("TButton",padding=(11,8),background=PANEL,bordercolor=BORDER,relief="flat")
    s.map("TButton",background=[("disabled","#e7edf2"),("active","#dfe9f0")],foreground=[("disabled","#81909b")])
    s.configure("Primary.TButton",background=ACCENT,foreground="white",bordercolor=ACCENT)
    s.map("Primary.TButton",background=[("disabled","#a2bbb9"),("active","#09635a")],foreground=[("disabled","#ffffff"),("active","#ffffff")])
    s.configure("Danger.TButton",background="#fff0ec",foreground="#a3422a",bordercolor="#ffdbce")
    s.map("Danger.TButton",background=[("disabled","#e7edf2"),("active","#fbded5")])
    s.configure("Sidebar.TFrame",background="#152b39")
    s.configure("Sidebar.TLabel",background="#152b39",foreground="#b5cad8")
    s.configure("Section.TButton",background="#223e50",foreground="#e2eef4",anchor="w",padding=(10,9),font=("Segoe UI",10,"bold"),borderwidth=0)
    s.map("Section.TButton",background=[("active","#325365")],foreground=[("active","#ffffff")])
    s.configure("Nav.TButton",anchor="w",padding=(12,8),background="#152b39",foreground="#ebf3f8",borderwidth=0)
    s.map("Nav.TButton",background=[("disabled","#152b39"),("active","#285365")],foreground=[("disabled","#8499a6"),("active","#ffffff")])
    s.configure("Treeview",background=PANEL,fieldbackground=PANEL,foreground=INK,rowheight=34,borderwidth=0)
    s.configure("Treeview.Heading",background="#e8eef5",foreground=INK,font=("Segoe UI",10,"bold"),padding=9)
    s.map("Treeview",background=[("selected","#d1eeea")],foreground=[("selected",INK)])
    s.configure("TNotebook",background=PANEL,borderwidth=0)
    s.configure("TNotebook.Tab",padding=(14,9))
    s.map("TNotebook.Tab",background=[("selected",PANEL),("!selected","#e8eef5")],foreground=[("selected",ACCENT)])
    s.configure("TEntry",fieldbackground=PANEL,padding=7,bordercolor=BORDER)
    s.configure("TCombobox",fieldbackground=PANEL,padding=6,bordercolor=BORDER)
    s.map("TCombobox",fieldbackground=[("readonly",PANEL)])
    s.configure("Horizontal.TProgressbar",background=ACCENT,troughcolor="#dce7ee")
