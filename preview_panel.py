"""Searchable metadata-only file tree for an export preview."""

from pathlib import PurePosixPath
import tkinter as tk
from tkinter import ttk

from ui_components import COLORS as C, label


def readable_size(size):
    if size is None:
        return "—"
    if size >= 1024 * 1024:
        return f"{size / 1024 / 1024:.2f} MiB"
    return f"{size / 1024:.1f} KiB"


class PreviewPanel(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="white")
        self.result = None
        self.search = tk.StringVar()
        self.filter = tk.StringVar(value="All")
        self.summary = tk.StringVar(value="No preview yet. Choose a project, then scan its files.")
        self.note = tk.StringVar(value="Excluded folders appear once; their contents are not scanned.")
        self.selection_note = tk.StringVar(value="Select a row to see its full path and inclusion reason.")
        self.rows = {}
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        toolbar = tk.Frame(self, bg="white")
        toolbar.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        label(toolbar, "Search files", size=12, color=C["muted"]).pack(side="left", padx=(0, 10))
        ttk.Entry(toolbar, textvariable=self.search, font=("Segoe UI", -14)).pack(side="left", fill="x", expand=True)
        picker = ttk.Combobox(toolbar, textvariable=self.filter, values=("All", "Included", "Skipped"), state="readonly", width=10, font=("Segoe UI", -13))
        picker.pack(side="left", padx=(10, 0))
        label(self, textvariable=self.summary, size=12, bold=True).grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 10))
        self.tree = ttk.Treeview(self, columns=("status", "size", "reason"), show="tree headings", height=5)
        self.tree.heading("#0", text="Project files")
        self.tree.heading("status", text="Status")
        self.tree.heading("size", text="Size")
        self.tree.heading("reason", text="Reason")
        self.tree.column("#0", width=280, minwidth=200)
        self.tree.column("status", width=85, minwidth=85, stretch=False)
        self.tree.column("size", width=85, minwidth=85, stretch=False)
        self.tree.column("reason", width=270, minwidth=190)
        self.tree.tag_configure("skip", foreground=C["muted"])
        self.tree.tag_configure("include", foreground=C["green"])
        self.tree.grid(row=2, column=0, sticky="nsew")
        vertical = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        vertical.grid(row=2, column=1, sticky="ns")
        horizontal = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        horizontal.grid(row=3, column=0, sticky="ew")
        self.tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        self.note_label = label(self, textvariable=self.note, size=12, color=C["muted"], justify="left")
        self.note_label.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self.selection_label = label(self, textvariable=self.selection_note, size=12, color=C["muted"], justify="left", height=2)
        self.selection_label.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        self.bind("<Configure>", lambda event: self.resize_labels(event.width))
        self.tree.bind("<<TreeviewSelect>>", self.selected)
        self.search.trace_add("write", lambda *_: self.render())
        self.filter.trace_add("write", lambda *_: self.render())

    def resize_labels(self, width):
        self.note_label.configure(wraplength=max(250, width - 10))
        self.selection_label.configure(wraplength=max(250, width - 10))

    def clear(self):
        self.result = None
        self.tree.delete(*self.tree.get_children())
        self.rows = {}
        self.summary.set("No current preview. Click Refresh preview to scan this project.")
        self.note.set("Excluded folders appear once; their contents are not scanned.")
        self.selection_note.set("Select a row to see its full path and inclusion reason.")

    def set_result(self, result):
        self.result = result
        self.summary.set(f"{result.included:,} included  ·  {sum(result.skipped.values()):,} skipped items  ·  Estimated output: {readable_size(result.estimated_bytes)}")
        self.note.set("\n".join(result.warnings) if result.warnings else "Snapshot of the current files. Refresh after editing files; export always scans again.")
        self.render()

    def render(self):
        self.tree.delete(*self.tree.get_children())
        self.rows = {}
        if self.result is None:
            return
        query = self.search.get().strip().lower()
        mode = self.filter.get()
        directories = {}

        def parent_row(parts):
            parent = ""
            for index, name in enumerate(parts):
                relative = "/".join(parts[:index + 1])
                if relative not in directories:
                    directories[relative] = self.tree.insert(parent, "end", text=name + "/", values=("Folder", "", ""), open=True)
                parent = directories[relative]
            return parent

        matched = 0
        for entry in self.result.entries:
            if mode == "Included" and not entry.included or mode == "Skipped" and entry.included:
                continue
            if query and query not in (entry.path + " " + entry.reason).lower():
                continue
            parts = PurePosixPath(entry.path).parts or (".",)
            parent = parent_row(parts[:-1])
            item = self.tree.insert(parent, "end", text=parts[-1] + ("/" if entry.kind == "folder" else ""), values=("Included" if entry.included else "Skipped", readable_size(entry.size), entry.reason), tags=("include" if entry.included else "skip",))
            self.rows[item] = entry
            matched += 1
        self.selection_note.set(f"{matched:,} matching entries. Select a row for details." if matched else "No entries match your search and filter.")

    def selected(self, _event=None):
        selection = self.tree.selection()
        entry = self.rows.get(selection[0]) if selection else None
        if entry:
            self.selection_note.set(f"{entry.path}\n{entry.reason}")
