"""Searchable project explorer beside a protected, read-only code viewer."""

from pathlib import PurePosixPath
import tkinter as tk
from tkinter import ttk

from ui_components import COLORS as C, label
from code_viewer import CodeViewer, language_for


def readable_size(size):
    if size is None:
        return "—"
    if size >= 1024 * 1024:
        return f"{size / 1024 / 1024:.2f} MiB"
    return f"{size / 1024:.1f} KiB"


class PreviewPanel(tk.Frame):
    def __init__(self, parent, on_open=None):
        super().__init__(parent, bg=C["surface"])
        self.on_open = on_open or (lambda entry: None)
        self.result = None
        self.selected_path = None
        self.search = tk.StringVar()
        self.filter = tk.StringVar(value="All")
        self.summary = tk.StringVar(value="Choose a project, then scan its files.")
        self.note = tk.StringVar(value="Skipped files and excluded folder contents stay hidden.")
        self.selection_note = tk.StringVar(value="Select a file to see its path and scan decision.")
        self.rows = {}
        self.directory_rows = {}
        self.item_types = {}
        self.icons = {}
        self.icon_key = None
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        toolbar = tk.Frame(self, bg=C["surface"])
        self.toolbar = toolbar
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        label(toolbar, "Find files", size=12, color=C["muted"]).pack(side="left", padx=(0, 10))
        self.search_entry = ttk.Entry(toolbar, textvariable=self.search, font=("Segoe UI", -13))
        self.search_entry.pack(side="left", fill="x", expand=True)
        picker = ttk.Combobox(toolbar, textvariable=self.filter, values=("All", "Included", "Skipped"), state="readonly", width=9, font=("Segoe UI", -12))
        picker.pack(side="left", padx=(10, 0))
        label(self, textvariable=self.summary, size=12, color=C["muted"]).grid(row=1, column=0, sticky="w", pady=(0, 12))
        self.panes = tk.PanedWindow(self, orient="horizontal", bg=C["border"], bd=0, sashwidth=4, sashrelief="flat", showhandle=False, opaqueresize=True)
        self.panes.grid(row=2, column=0, sticky="nsew")
        explorer = tk.Frame(self.panes, bg=C["surface"])
        explorer.columnconfigure(0, weight=1)
        explorer.rowconfigure(1, weight=1)
        label(explorer, "EXPLORER", size=10, bold=True, color=C["muted"]).grid(row=0, column=0, sticky="w", padx=7, pady=(8, 10))
        self.tree = ttk.Treeview(explorer, columns=("decision",), show="tree", height=6, style="Explorer.Treeview", selectmode="browse")
        self.tree.column("#0", width=205, minwidth=125)
        self.tree.column("decision", width=42, minwidth=42, stretch=False, anchor="e")
        self.tree.grid(row=1, column=0, sticky="nsew")
        vertical = ttk.Scrollbar(explorer, orient="vertical", command=self.tree.yview)
        vertical.grid(row=1, column=1, sticky="ns")
        horizontal = ttk.Scrollbar(explorer, orient="horizontal", command=self.tree.xview)
        horizontal.grid(row=2, column=0, sticky="ew")
        self.tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        self.selection_label = label(explorer, textvariable=self.selection_note, size=11, color=C["muted"], justify="left", wraplength=230, height=3)
        self.selection_label.grid(row=3, column=0, columnspan=2, sticky="ew", padx=7, pady=(8, 2))
        explorer.bind("<Configure>", lambda event: self.selection_label.configure(wraplength=max(130, event.width - 16)))
        self.viewer = CodeViewer(self.panes)
        self.panes.add(explorer, minsize=185, width=255, stretch="never")
        self.panes.add(self.viewer, minsize=280, stretch="always")
        self.note_label = label(self, textvariable=self.note, size=11, color=C["muted"], justify="left")
        self.note_label.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        self.bind("<Configure>", lambda event: self.note_label.configure(wraplength=max(250, event.width - 10)))
        self.tree.bind("<<TreeviewSelect>>", self.selected)
        self.tree.bind("<Return>", self.selected)
        self.search.trace_add("write", lambda *_: self.render())
        self.filter.trace_add("write", lambda *_: self.render())
        self.refresh_appearance(C, 1)

    def clear(self):
        self.result = None
        self.selected_path = None
        self.tree.delete(*self.tree.get_children())
        self.rows = {}
        self.directory_rows = {}
        self.item_types = {}
        self.summary.set("Scanning project files…")
        self.note.set("Checking exclusions, encoding, size limits, and possible credentials.")
        self.selection_note.set("The explorer will appear when the scan completes.")
        self.viewer.placeholder("Scanning project…", "The file list and inclusion decisions will appear shortly.")

    def invalidate(self):
        self.viewer.placeholder("Refresh the file list", "Project settings changed. Refresh preview before opening a file.")

    def set_result(self, result):
        self.result = result
        self.viewer.placeholder()
        self.summary.set(f"{result.included:,} included  ·  {sum(result.skipped.values()):,} skipped items  ·  {readable_size(result.estimated_bytes)} estimated export")
        self.note.set("\n".join(result.warnings) if result.warnings else "Read-only preview. Files are checked again when opened and when exported.")
        if result.warnings:
            self.note_label.grid()
        else:
            self.note_label.grid_remove()
        self.render()

    def render(self):
        selected = self.selected_path
        expanded = {path: self.tree.item(item, "open") for item, path in self.directory_rows.items() if self.tree.exists(item)}
        self.tree.delete(*self.tree.get_children())
        self.rows = {}
        self.directory_rows = {}
        self.item_types = {}
        self.selected_path = None
        if self.result is None:
            return
        query, mode = self.search.get().strip().lower(), self.filter.get()
        directories = {}

        def insert(parent, name, kind, *, decision="", open=False, tags=()):
            item = self.tree.insert(parent, "end", text=name, image=self.icon_for(kind), values=(decision,), open=open, tags=tags)
            self.item_types[item] = kind
            return item

        def parent_row(parts):
            parent = ""
            for index, name in enumerate(parts):
                relative = "/".join(parts[:index + 1])
                if relative not in directories:
                    item = insert(parent, name, "folder", open=bool(query) or expanded.get(relative, True))
                    directories[relative] = item
                    self.directory_rows[item] = relative
                parent = directories[relative]
            return parent

        restore = None
        for entry in self.result.entries:
            if mode == "Included" and not entry.included or mode == "Skipped" and entry.included:
                continue
            if query and query not in (entry.path + " " + entry.reason).lower():
                continue
            parts = PurePosixPath(entry.path).parts or (".",)
            kind = "folder" if entry.kind == "folder" else language_for(entry.path)
            item = insert(parent_row(parts[:-1]), parts[-1], kind, decision="" if entry.included else "Skip", tags=("source_file" if entry.included else "skipped_file",))
            self.rows[item] = entry
            if entry.path == selected:
                restore = item
        self.selection_note.set(f"{len(self.rows):,} matching entries.\nSelect a source file to open it." if self.rows else "No files match your search and filter.")
        if restore:
            self.tree.selection_set(restore)
        elif selected:
            self.viewer.placeholder()

    def selected(self, _event=None):
        selection = self.tree.selection()
        item = selection[0] if selection else None
        entry = self.rows.get(item)
        self.selected_path = entry.path if entry else None
        self.on_open(entry)
        if entry:
            self.selection_note.set(f"{entry.path}\n{entry.reason}  ·  {readable_size(entry.size)}")
            if not entry.included or entry.kind != "file":
                self.viewer.placeholder("Contents hidden", entry.reason + ". Skipped files and folders are not opened.")
        elif item:
            self.selection_note.set(self.directory_rows.get(item, "Project folder"))
            self.viewer.placeholder("Select a source file", "Expand a folder and select an included file.")
        else:
            self.viewer.placeholder()

    def icon_for(self, kind):
        if kind not in self.icons:
            colors = {"folder": C["muted"], "HTML": C["syntax_tag"], "XML": C["syntax_tag"], "CSS": C["syntax_function"], "SCSS": C["syntax_function"], "Python": C["accent"], "JavaScript": C["syntax_number"], "TypeScript": C["accent"], "JSON": C["syntax_number"]}
            color = colors.get(kind, C["muted"])
            icon = tk.PhotoImage(master=self, width=16, height=18)
            if kind == "folder":
                icon.put(color, to=(1, 5, 7, 7))
                icon.put(color, to=(1, 7, 15, 15))
                icon.put(C["surface"], to=(2, 8, 14, 14))
            else:
                icon.put(color, to=(3, 2, 12, 4))
                icon.put(color, to=(3, 4, 14, 16))
                icon.put(C["surface"], to=(4, 5, 13, 15))
                icon.put(color, to=(6, 8, 11, 9))
                icon.put(color, to=(6, 11, 11, 12))
            self.icons[kind] = icon
        return self.icons[kind]

    def refresh_appearance(self, palette, scale):
        key = (palette["surface"], palette["accent"])
        if self.icon_key != key:
            previous_icons = self.icons
            self.icons = {}
            self.icon_key = key
            for item, kind in self.item_types.items():
                if self.tree.exists(item):
                    self.tree.item(item, image=self.icon_for(kind))
        self.tree.tag_configure("source_file", foreground=palette["text"])
        self.tree.tag_configure("skipped_file", foreground=palette["muted"])
        self.panes.configure(bg=palette["border"])
