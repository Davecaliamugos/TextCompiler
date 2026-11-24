"""A form viewport that remains usable with large text and smaller windows."""

import tkinter as tk
from tkinter import ttk
from appearance import COLORS


class ScrollablePage(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=COLORS["bg"])
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.canvas = tk.Canvas(self, bg=COLORS["bg"], highlightthickness=0, borderwidth=0)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.scrollbar.grid(row=0, column=1, sticky="ns")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.content = tk.Frame(self.canvas, bg=COLORS["bg"])
        self.content.columnconfigure(0, weight=1)
        self.window = self.canvas.create_window((0, 0), window=self.content, anchor="nw")
        self.canvas.bind("<Configure>", self.fit)
        self.content.bind("<Configure>", self.fit)
        self.bind_wheel()

    def fit(self, _event=None):
        width = max(1, self.canvas.winfo_width())
        height = max(self.canvas.winfo_height(), self.content.winfo_reqheight())
        self.canvas.itemconfigure(self.window, width=width, height=height)
        self.canvas.configure(scrollregion=(0, 0, width, height))
        if self.content.winfo_reqheight() > self.canvas.winfo_height():
            self.scrollbar.grid()
        else:
            self.scrollbar.grid_remove()
            self.canvas.yview_moveto(0)

    def bind_wheel(self):
        def bind(widget):
            if isinstance(widget, (tk.Text, tk.Listbox, ttk.Treeview)):
                return
            if not getattr(widget, "_form_wheel_bound", False):
                widget.bind("<MouseWheel>", self.wheel, add="+")
                widget._form_wheel_bound = True
            for child in widget.winfo_children():
                bind(child)
        bind(self)

    def wheel(self, event):
        if self.content.winfo_reqheight() > self.canvas.winfo_height():
            self.canvas.yview_scroll(-int(event.delta / 120) or (-1 if event.delta > 0 else 1), "units")
        return "break"
