"""Searchable command palette with accent-insensitive matching."""
import unicodedata
import tkinter as tk
from tkinter import ttk

from src import VERSION

def normalize(value):
    return "".join(c for c in unicodedata.normalize("NFD",value.casefold().replace("đ","d")) if not unicodedata.combining(c))

def search_commands(commands,query):
    tokens=normalize(query).split()
    return [c for c in commands if all(t in normalize(c[0]+" "+c[1]) for t in tokens)]

def command_palette(app,commands):
    win=tk.Toplevel(app.root);win.title("Tìm chức năng");win.geometry("640x480");win.transient(app.root);win.grab_set()
    frame=ttk.Frame(win,padding=16);frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Tìm chức năng",style="Title.TLabel").pack(anchor="w")
    ttk.Label(frame,text="Gõ tên hoặc nhóm · ↑ ↓ chọn · Enter mở · Esc đóng").pack(anchor="w",pady=6)
    query=tk.StringVar();entry=ttk.Entry(frame,textvariable=query);entry.pack(fill="x",pady=6)
    box=ttk.Frame(frame);box.pack(fill="both",expand=True)
    tree=ttk.Treeview(box,columns=("name","group"),show="headings",selectmode="browse")
    tree.heading("name",text="Chức năng");tree.heading("group",text="Nhóm")
    tree.column("name",width=360);tree.column("group",width=180)
    scroll=ttk.Scrollbar(box,command=tree.yview);tree.configure(yscrollcommand=scroll.set);scroll.pack(side="right",fill="y");tree.pack(fill="both",expand=True)
    matches=[]
    def refresh(*_):
        nonlocal matches
        matches=search_commands(commands,query.get())
        tree.delete(*tree.get_children())
        for i,(label,group,_) in enumerate(matches):tree.insert("","end",iid=str(i),values=(label,group))
        if matches:tree.selection_set("0");tree.focus("0")
    def run(event=None):
        sel=tree.selection()
        if sel:
            callback=matches[int(sel[0])][2]
            win.destroy();app.guard(callback)
        return "break"
    def move(n):
        if not matches:return "break"
        current=int(tree.selection()[0]) if tree.selection() else 0
        i=str(max(0,min(len(matches)-1,current+n)));tree.selection_set(i);tree.focus(i);tree.see(i)
        return "break"
    query.trace_add("write",refresh)
    for widget in (entry,tree):
        widget.bind("<Return>",run);widget.bind("<Up>",lambda e:move(-1));widget.bind("<Down>",lambda e:move(1))
    tree.bind("<Double-1>",run);win.bind("<Escape>",lambda e:win.destroy())
    ttk.Button(frame,text="Mở chức năng",command=run,style="Primary.TButton").pack(anchor="e",pady=8)
    refresh();entry.focus_set()
