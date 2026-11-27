"""Lazy project-folder checklist for adding several exclusions in one action."""

import os
from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import ttk

from compile_codebase import PROTECTED_DIRS, matches_exclusion
from ui_components import COLORS as C, label


def folder_rules_from_paths(source, paths):
    """Validate the entire batch before returning project-relative folder rules."""
    root = Path(source).resolve(strict=True)
    rules = {}
    for selected in paths:
        candidate = Path(selected).absolute()
        try:
            relative = candidate.relative_to(root)
        except ValueError:
            raise ValueError("Choose folders inside the current project.") from None
        if not relative.parts or any(part in ("..", ".") for part in relative.parts):
            raise ValueError("Choose project subfolders, not the project root.")
        current = root
        for part in relative.parts:
            current /= part
            info = current.lstat()
            if current.is_symlink() or getattr(info, "st_file_attributes", 0) & 0x400:
                raise ValueError("Linked folders cannot be selected.")
            if part.lower() in PROTECTED_DIRS:
                raise ValueError("Protected folders are already excluded automatically.")
        if not candidate.is_dir() or not candidate.resolve(strict=True).is_relative_to(root):
            raise ValueError("A selected folder is no longer available inside this project.")
        value = relative.as_posix()
        rules.setdefault(value.casefold(), value)
    return list(rules.values())


def list_project_folders(source, relative="", existing_rules=()):
    root = Path(source).resolve(strict=True)
    parent = root / relative
    if relative:
        folder_rules_from_paths(root, [parent])
    rows = []
    with os.scandir(parent) as entries:
        for entry in entries:
            try:
                if not entry.is_dir(follow_symlinks=False) or entry.is_symlink():
                    continue
                if getattr(entry.stat(follow_symlinks=False), "st_file_attributes", 0) & 0x400:
                    continue
            except OSError:
                continue
            path = (parent / entry.name).relative_to(root).as_posix()
            protected = entry.name.lower() in PROTECTED_DIRS
            already = protected or matches_exclusion(path.lower(), [rule.lower() for rule in existing_rules])
            rows.append((entry.name, path, already))
    return sorted(rows, key=lambda row: row[0].casefold())


class FolderExclusionPicker(tk.Toplevel):
    def __init__(self, parent, source, existing_rules, on_add):
        super().__init__(parent)
        self.source = Path(source).resolve(strict=True)
        self.existing_rules = tuple(existing_rules)
        self.on_add = on_add
        self.paths = {}
        self.unavailable = set()
        self.checked = set()
        self.loaded = set()
        self.loading = set()
        self.events = queue.Queue()
        self.poll_id = None
        self.title("Exclude project folders")
        self.transient(parent)
        self.geometry("700x510")
        self.minsize(560, 400)
        self.configure(bg=C["surface"])
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        header = tk.Frame(self, bg=C["surface"], padx=22, pady=18)
        header.grid(row=0, column=0, sticky="ew")
        label(header, "Exclude folders", size=20, bold=True).pack(anchor="w")
        label(header, f"Project: {self.source.name}", size=12, color=C["muted"]).pack(anchor="w", pady=(5, 9))
        help_text = label(header, "Tick several folders, then add them together. Each selection excludes its entire folder tree.", size=12, color=C["muted"], wraplength=620, justify="left")
        help_text.pack(anchor="w", fill="x")
        help_text.bind("<Configure>", lambda event: help_text.configure(wraplength=max(250, event.width)))
        content = tk.Frame(self, bg=C["surface"])
        content.grid(row=1, column=0, sticky="nsew", padx=22)
        content.columnconfigure(0, weight=1)
        content.rowconfigure(0, weight=1)
        self.tree = ttk.Treeview(content, columns=("pick",), show="tree headings", selectmode="extended", height=10)
        self.tree.heading("#0", text="Project folders")
        self.tree.heading("pick", text="Exclude")
        self.tree.column("#0", width=485, minwidth=250)
        self.tree.column("pick", width=100, minwidth=100, stretch=False, anchor="center")
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(content, orient="vertical", command=self.tree.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.detail = tk.StringVar(value="Loading project folders…")
        detail = label(self, textvariable=self.detail, size=12, color=C["muted"], height=2, wraplength=620, justify="left")
        detail.grid(row=2, column=0, sticky="ew", padx=22, pady=(8, 4))
        detail.bind("<Configure>", lambda event: detail.configure(wraplength=max(250, event.width)))
        tip = label(self, "Tip: Ctrl/Shift selects several rows; Space ticks or unticks them. Already skipped folders need no extra rule.", size=11, color=C["muted"], wraplength=620, justify="left")
        tip.grid(row=3, column=0, sticky="ew", padx=22, pady=(0, 12))
        tip.bind("<Configure>", lambda event: tip.configure(wraplength=max(250, event.width)))
        footer = tk.Frame(self, bg=C["header"], padx=22, pady=13)
        footer.grid(row=4, column=0, sticky="ew")
        self.count = tk.StringVar(value="0 folders selected")
        label(footer, textvariable=self.count, size=12, color=C["muted"]).pack(side="left")
        self.add_button = ttk.Button(footer, text="Add folders", style="Accent.TButton", command=self.apply, state="disabled")
        self.add_button.pack(side="right")
        ttk.Button(footer, text="Cancel", command=self.destroy).pack(side="right", padx=(0, 8))
        ttk.Button(footer, text="Clear", style="Compact.TButton", command=self.clear_selection).pack(side="right", padx=(0, 8))
        self.tree.bind("<Button-1>", self.click)
        self.tree.bind("<space>", self.toggle_selected)
        self.tree.bind("<<TreeviewOpen>>", lambda _event: self.load_children(self.tree.focus()))
        self.tree.bind("<<TreeviewSelect>>", self.show_path)
        self.bind("<Escape>", lambda _event: self.destroy())
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.refresh_appearance(C, getattr(parent.appearance, "scale", 1))
        parent.appearance.apply_to(self)
        self.grab_set()
        self.tree.focus_set()
        self.load_children("")
        self.poll_id = self.after(50, self.poll)

    def load_children(self, item):
        if item in self.loaded or item in self.loading or item in self.unavailable:
            return
        if item and item not in self.paths:
            return
        self.loading.add(item)
        relative = self.paths.get(item, "")
        def worker():
            try:
                self.events.put((item, list_project_folders(self.source, relative, self.existing_rules), None))
            except (OSError, ValueError):
                self.events.put((item, [], "Could not load this folder. Check that it still exists and is readable."))
        threading.Thread(target=worker, daemon=True).start()

    def poll(self):
        try:
            while True:
                item, rows, error = self.events.get_nowait()
                self.loading.discard(item)
                if item and not self.tree.exists(item):
                    continue
                children = self.tree.get_children(item)
                if children:
                    self.tree.delete(*children)
                self.loaded.add(item)
                for name, path, already in rows:
                    child = self.tree.insert(item, "end", text=name, values=("Already skipped" if already else "☐",), tags=("unavailable",) if already else ())
                    self.paths[child] = path
                    if already:
                        self.unavailable.add(child)
                    else:
                        self.tree.insert(child, "end", text="Expand to load subfolders", tags=("unavailable",))
                if error:
                    self.detail.set(error)
                elif not item:
                    self.detail.set("Select project subfolders. No folder contents are opened." if rows else "This project has no selectable subfolders.")
        except queue.Empty:
            pass
        self.poll_id = self.after(50, self.poll)

    def click(self, event):
        item = self.tree.identify_row(event.y)
        if self.tree.identify_region(event.x, event.y) == "cell" and self.tree.identify_column(event.x) == "#1":
            self.tree.selection_set(item)
            self.toggle_items([item])
            return "break"

    def toggle_selected(self, _event=None):
        self.toggle_items(self.tree.selection())
        return "break"

    def toggle_items(self, items):
        items = [item for item in items if item in self.paths and item not in self.unavailable]
        checking = not all(self.paths[item] in self.checked for item in items)
        for item in items:
            path = self.paths[item]
            if checking:
                self.checked.add(path)
            else:
                self.checked.discard(path)
            self.tree.set(item, "pick", "☑" if path in self.checked else "☐")
        self.count.set(f"{len(self.checked)} folder{'s' if len(self.checked) != 1 else ''} selected")
        self.add_button.configure(state="normal" if self.checked else "disabled")

    def clear_selection(self):
        self.checked.clear()
        for item in self.paths:
            if item not in self.unavailable:
                self.tree.set(item, "pick", "☐")
        self.count.set("0 folders selected")
        self.add_button.configure(state="disabled")

    def show_path(self, _event=None):
        selected = self.tree.selection()
        if selected and selected[0] in self.paths:
            self.detail.set(self.paths[selected[0]])

    def apply(self):
        if self.checked and self.on_add([self.source / value for value in sorted(self.checked)]):
            self.destroy()

    def refresh_appearance(self, palette, scale):
        self.tree.tag_configure("unavailable", foreground=palette["muted"])
        self.tree.column("pick", width=round(112 * scale), minwidth=round(112 * scale))

    def destroy(self):
        if self.poll_id is not None:
            self.after_cancel(self.poll_id)
            self.poll_id = None
        super().destroy()
