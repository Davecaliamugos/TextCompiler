"""A searchable recent-project dialog, replacing the native path combobox."""

from pathlib import Path
import tkinter as tk
from tkinter import ttk

from ui_components import COLORS as C, label


class ProjectPicker(ttk.Frame):
    def __init__(self, parent, *, textvariable, command):
        super().__init__(parent, style="Card.TFrame")
        self.variable = textvariable
        self.command = command
        self.values = ()
        self.enabled = True
        self.dialog = None
        self.button = ttk.Button(self, text="Recent projects…", command=self.open_dialog, style="Compact.TButton", state="disabled")
        self.button.pack()

    def configure(self, cnf=None, **kwargs):
        if isinstance(cnf, dict):
            kwargs = {**cnf, **kwargs}
            cnf = None
        if "values" in kwargs:
            self.values = tuple(kwargs.pop("values"))
        if "state" in kwargs:
            self.enabled = kwargs.pop("state") != "disabled"
        self.button.configure(state="normal" if self.enabled and self.values else "disabled")
        if cnf is not None or kwargs:
            return super().configure(cnf, **kwargs)

    config = configure

    def cget(self, key):
        if key == "values":
            return self.values
        if key == "state":
            return "readonly" if self.enabled else "disabled"
        return super().cget(key)

    def __getitem__(self, key):
        return self.cget(key)

    def open_dialog(self):
        if not self.enabled or not self.values:
            return
        if self.dialog is not None and self.dialog.winfo_exists():
            self.dialog.lift()
            return
        dialog = tk.Toplevel(self)
        self.dialog = dialog
        dialog.title("Recent projects")
        dialog.transient(self.winfo_toplevel())
        dialog.geometry("760x470")
        dialog.minsize(600, 380)
        dialog.configure(bg="white")
        dialog.columnconfigure(0, weight=1)
        dialog.rowconfigure(2, weight=1)
        header = tk.Frame(dialog, bg="white", padx=22, pady=18)
        header.grid(row=0, column=0, sticky="ew")
        label(header, "Recent projects", size=20, bold=True).pack(anchor="w")
        label(header, "Open a project with its saved exclusions and export settings.", size=13, color=C["muted"]).pack(anchor="w", pady=(5, 0))
        self.search = tk.StringVar()
        search_row = tk.Frame(dialog, bg="white")
        search_row.grid(row=1, column=0, sticky="ew", padx=22, pady=(0, 14))
        label(search_row, "Search", size=13, color=C["muted"]).pack(side="left", padx=(0, 12))
        search = ttk.Entry(search_row, textvariable=self.search, font=("Segoe UI", -14))
        search.pack(side="left", fill="x", expand=True)
        table = tk.Frame(dialog, bg="white")
        table.grid(row=2, column=0, sticky="nsew", padx=22)
        table.columnconfigure(0, weight=1)
        table.rowconfigure(0, weight=1)
        self.tree = ttk.Treeview(table, columns=("name", "location"), show="headings", selectmode="browse", style="Projects.Treeview")
        self.tree.heading("name", text="Project")
        self.tree.heading("location", text="Location")
        self.tree.column("name", width=170, minwidth=140, stretch=False)
        self.tree.column("location", width=450, minwidth=200)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.empty = tk.Label(self.tree, text="No projects match your search.", font=("Segoe UI", -14), bg="white", fg=C["muted"])
        self.detail = tk.StringVar(value="Search by project name or folder path.")
        detail = label(dialog, textvariable=self.detail, size=12, color=C["muted"], justify="left", height=2)
        detail.grid(row=3, column=0, sticky="ew", padx=22, pady=(10, 8))
        detail.bind("<Configure>", lambda event: detail.configure(wraplength=max(300, event.width)))
        footer = tk.Frame(dialog, bg=C["header"], padx=22, pady=14)
        footer.grid(row=4, column=0, sticky="ew")
        self.count = tk.StringVar()
        label(footer, textvariable=self.count, size=12, color=C["muted"]).pack(side="left")
        self.open_button = ttk.Button(footer, text="Open project", style="Accent.TButton", command=self.open_selected, state="disabled")
        self.open_button.pack(side="right")
        ttk.Button(footer, text="Cancel", command=dialog.destroy).pack(side="right", padx=(0, 8))
        self.search.trace_add("write", lambda *_: self.filter_projects())
        self.tree.bind("<<TreeviewSelect>>", self.selected)
        self.tree.bind("<Double-1>", lambda event: self.open_selected())
        self.tree.bind("<Return>", lambda event: self.open_selected())
        search.bind("<Down>", self.focus_list)
        search.bind("<Return>", lambda event: self.open_selected())
        dialog.bind("<Escape>", lambda event: dialog.destroy())
        self.filter_projects()
        dialog.grab_set()
        appearance = getattr(self.winfo_toplevel(), "appearance", None)
        if appearance:
            appearance.apply_to(dialog)
        search.focus_set()

    def filter_projects(self):
        self.tree.delete(*self.tree.get_children())
        self.sources = {}
        query = self.search.get().strip().casefold()
        for source in self.values:
            if query and query not in source.casefold():
                continue
            path = Path(source)
            item = self.tree.insert("", "end", values=(path.name or str(path), str(path.parent)))
            self.sources[item] = source
        self.count.set(f"{len(self.sources)} of {len(self.values)} projects")
        self.open_button.configure(state="disabled")
        self.detail.set("Select a project to see its full folder path.")
        if self.sources:
            self.empty.place_forget()
            selected = next((item for item, source in self.sources.items() if source == self.variable.get()), next(iter(self.sources)))
            self.tree.selection_set(selected)
            self.tree.focus(selected)
            self.selected()
        else:
            self.empty.place(relx=0.5, rely=0.5, anchor="center")
            self.detail.set("Try another project name or part of its path.")

    def selected(self, _event=None):
        selection = self.tree.selection()
        source = self.sources.get(selection[0]) if selection else None
        self.open_button.configure(state="normal" if source else "disabled")
        if source:
            self.detail.set(source)

    def focus_list(self, _event=None):
        self.tree.focus_set()
        return "break"

    def open_selected(self):
        selection = self.tree.selection()
        source = self.sources.get(selection[0]) if selection else None
        if not source:
            return "break"
        self.variable.set(source)
        self.dialog.destroy()
        self.command()
        self.button.focus_set()
        return "break"
