"""Grouped preference rows with descriptive labels and right-aligned controls."""

import tkinter as tk
from tkinter import ttk

from ui_components import COLORS as C, card, label
from desktop_controls import Switch
from scrollable_page import ScrollablePage


def build_settings(app, page):
    page.rowconfigure(0, weight=1)
    viewport = ScrollablePage(page)
    app.settings_viewport = viewport
    viewport.grid(row=0, column=0, sticky="nsew")
    body = viewport.content
    app.preference_combos = []
    app.startup_switches = []

    def section(index, title):
        label(body, title, size=13, bold=True, color=C["muted"]).grid(row=index * 2, column=0, sticky="w", padx=3, pady=(2 if index == 0 else 18, 10))
        border, inner = card(body, padding=18)
        border.grid(row=index * 2 + 1, column=0, sticky="ew")
        return inner

    def setting(group, index, title, description=None, variable=None):
        if index:
            tk.Frame(group, bg=C["border"], height=1).pack(fill="x", pady=15)
        row = tk.Frame(group, bg=C["surface"])
        row.pack(fill="x")
        row.columnconfigure(0, weight=1)
        copy = tk.Frame(row, bg=C["surface"])
        copy.grid(row=0, column=0, sticky="ew", padx=(0, 18), pady=2)
        name = label(copy, title, size=14, justify="left")
        name.pack(anchor="w", fill="x")
        detail = label(copy, description or "", textvariable=variable, size=12, color=C["muted"], justify="left", wraplength=360)
        detail.pack(anchor="w", fill="x", pady=(5, 0))
        def fit(event):
            controls = [child for child in row.winfo_children() if child is not copy]
            control_width = max((child.winfo_reqwidth() for child in controls), default=160)
            width = max(140, event.width - control_width - 24)
            name.configure(wraplength=width)
            detail.configure(wraplength=width)
        row.bind("<Configure>", fit)
        return row

    appearance = section(0, "Appearance")
    for index, (title, description, variable, values) in enumerate((
        ("Theme", "Use your system appearance or choose a theme.", app.theme_choice, ("System", "Light", "Dark")),
        ("Text size", "Scale text across the app and its dialogs.", app.text_size_choice, ("100%", "115%", "130%")),
    )):
        row = setting(appearance, index, title, description)
        picker = ttk.Combobox(row, textvariable=variable, values=values, state="readonly", width=12, font=("Segoe UI", -14), style="Preference.TCombobox", justify="right")
        picker.grid(row=0, column=1, sticky="e", padx=(4, 0))
        app.preference_combos.append(picker)

    startup = section(1, "Startup")
    for index, (title, description, variable) in enumerate((
        ("Reopen last project", "Start with your last folder and its saved profile.", app.reopen_last_project),
        ("Remember window", "Restore its size and position on an available screen.", app.remember_window),
    )):
        row = setting(startup, index, title, description)
        switch = Switch(row, variable=variable, text=title)
        switch.grid(row=0, column=1, sticky="e", padx=(4, 0))
        app.controls.append(switch)
        app.startup_switches.append(switch)

    reset = section(2, "Reset preferences")
    for index, (title, description, action) in enumerate((
        ("Appearance", "Restore System theme and 100% text size.", app.reset_appearance),
        ("Startup", "Restore the default startup preferences.", app.reset_startup),
    )):
        row = setting(reset, index, title, description)
        app.button(row, "Reset", action, style="Compact.TButton").grid(row=0, column=1, sticky="e", padx=(4, 0))
    app.settings_project_summary = tk.StringVar(value="Open a project to reset its exclusions and limits.")
    row = setting(reset, 2, "Current project", variable=app.settings_project_summary)
    app.reset_project_button = app.button(row, "Reset defaults…", app.reset_project_settings, style="Compact.TButton")
    app.reset_project_button.grid(row=0, column=1, sticky="e", padx=(4, 0))
    note = label(body, "Changes save automatically. Resets keep your source files, exports, and other project profiles.", size=12, color=C["muted"], justify="left", wraplength=560)
    note.grid(row=6, column=0, sticky="ew", padx=3, pady=(14, 8))
    note.bind("<Configure>", lambda event: note.configure(wraplength=max(200, event.width)))
    viewport.bind_wheel()
