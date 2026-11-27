"""Shared visual components for the local desktop application."""

import tkinter as tk
from tkinter import ttk


from appearance import COLORS, configure_theme
from desktop_controls import RoundedPanel


def label(parent, text="", *, size=14, bold=False, color=None, bg=None, **kwargs):
    background = bg or parent.cget("background")
    return tk.Label(parent, text=text, font=("Segoe UI", -size, "bold" if bold else "normal"), fg=color or COLORS["text"], bg=background, anchor=kwargs.pop("anchor", "w"), **kwargs)


def card(parent, padding=20):
    panel = RoundedPanel(parent, padding=padding)
    return panel, panel.inner


class RuleList(ttk.Frame):
    """Searchable rules whose selection survives filtering and bulk changes."""

    def __init__(self, parent, rules, changed=None):
        super().__init__(parent, style="Card.TFrame")
        self.changed = changed or (lambda: None)
        self.enabled = True
        self.items = []
        self.search = tk.StringVar()
        self.count = tk.StringVar()
        top = tk.Frame(self, bg="white")
        top.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        label(top, "Search rules", size=12, color=COLORS["muted"]).pack(side="left", padx=(0, 10))
        self.search_entry = ttk.Entry(top, textvariable=self.search, font=("Segoe UI", -14))
        self.search_entry.pack(side="left", fill="x", expand=True)
        self.bulk_keep = ttk.Button(top, text="Keep shown", style="Compact.TButton", command=lambda: self.set_visible(False))
        self.bulk_keep.pack(side="left", padx=(8, 4))
        self.bulk_skip = ttk.Button(top, text="Skip shown", style="Compact.TButton", command=lambda: self.set_visible(True))
        self.bulk_skip.pack(side="left")
        self.tree = ttk.Treeview(self, columns=("skip", "rule"), show="headings", height=6, selectmode="extended")
        self.tree.heading("skip", text="Action")
        self.tree.heading("rule", text="Folder or pattern")
        self.tree.column("skip", width=112, minwidth=112, stretch=False, anchor="center")
        self.tree.column("rule", width=370, minwidth=180)
        self.tree.tag_configure("keep", foreground=COLORS["muted"])
        scroll = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.grid(row=1, column=0, sticky="nsew")
        scroll.grid(row=1, column=1, sticky="ns")
        bottom = tk.Frame(self, bg="white")
        bottom.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        label(bottom, textvariable=self.count, size=12, color=COLORS["muted"]).pack(side="left")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        self.tree.bind("<Button-1>", self.click)
        self.tree.bind("<space>", self.toggle_selected)
        self.search.trace_add("write", lambda *_: self.filter())
        self.empty = tk.Label(self.tree, text="No matching rules. Try another search.", bg="white", fg=COLORS["muted"], font=("Segoe UI", -14))
        self.reset(rules)

    def reset(self, rules):
        for item in self.items:
            self.tree.delete(item)
        self.items = [self.tree.insert("", "end", values=("Skip", rule)) for rule in rules]
        self.search.set("")
        self.update_count()

    def add(self, rule):
        self.add_many([rule])

    def add_many(self, rules):
        rules = list(dict.fromkeys(rule.strip().replace("\\", "/").strip("/") for rule in rules))
        rules = [rule for rule in rules if rule]
        if not rules:
            return
        self.search.set("")
        known = {self.tree.set(item, "rule").lower(): item for item in self.items}
        for rule in rules:
            item = known.get(rule.lower())
            if item is None:
                item = self.tree.insert("", "end", values=("Skip", rule))
                self.items.append(item)
                known[rule.lower()] = item
            else:
                self.set_item(item, True)
        self.tree.see(item)
        self.update_count()

    def set_item(self, item, skip):
        self.tree.set(item, "skip", "Skip" if skip else "Keep")
        self.tree.item(item, tags=() if skip else ("keep",))

    def toggle(self, item):
        if self.enabled and item:
            self.set_item(item, self.tree.set(item, "skip") != "Skip")
            self.update_count()

    def click(self, event):
        if self.tree.identify_region(event.x, event.y) == "cell":
            self.toggle(self.tree.identify_row(event.y))

    def toggle_selected(self, event):
        for item in self.tree.selection():
            self.toggle(item)
        return "break"

    def active_rules(self):
        return [self.tree.set(item, "rule") for item in self.items if self.tree.set(item, "skip") == "Skip"]

    def snapshot(self):
        return {self.tree.set(item, "rule"): self.tree.set(item, "skip") == "Skip" for item in self.items}

    def restore(self, states):
        known = {self.tree.set(item, "rule").lower(): item for item in self.items}
        for rule, skip in states.items():
            item = known.get(rule.lower())
            if item is None:
                item = self.tree.insert("", "end", values=("Skip", rule))
                self.items.append(item)
                known[rule.lower()] = item
            self.set_item(item, skip)
        self.update_count()

    def filter(self):
        query = self.search.get().strip().lower()
        for item in self.items:
            if query in self.tree.set(item, "rule").lower():
                self.tree.move(item, "", "end")
            else:
                self.tree.detach(item)
        if self.tree.get_children():
            self.empty.place_forget()
        else:
            self.empty.place(relx=0.5, rely=0.5, anchor="center")
        self.update_count()

    def set_visible(self, skip):
        if self.enabled:
            for item in self.tree.get_children():
                self.set_item(item, skip)
            self.update_count()

    def update_count(self):
        self.count.set(f"{len(self.active_rules())} active / {len(self.items)} rules  ·  {len(self.tree.get_children())} shown")
        self.changed()

    def set_enabled(self, enabled):
        self.enabled = enabled
        for control in (self.bulk_skip, self.bulk_keep, self.search_entry):
            control.configure(state="normal" if enabled else "disabled")
