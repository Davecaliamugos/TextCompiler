"""Grouped app preferences with immediate appearance changes and scoped resets."""

import tkinter as tk
from tkinter import ttk

from ui_components import COLORS as C, card, label
from scrollable_page import ScrollablePage


def build_settings(app, page):
    page.rowconfigure(0, weight=1)
    viewport = ScrollablePage(page)
    app.settings_viewport = viewport
    viewport.grid(row=0, column=0, sticky="nsew")
    body = viewport.content
    app.preference_combos = []

    def section(row, title):
        border, inner = card(body, padding=20)
        border.grid(row=row, column=0, sticky="ew", pady=(0, 16))
        inner.columnconfigure(0, weight=1)
        label(inner, title, size=16, bold=True).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 16))
        return inner

    appearance = section(0, "Appearance")
    for row, (title, variable, values) in enumerate((("Theme", app.theme_choice, ("System", "Light", "Dark")), ("Text size", app.text_size_choice, ("100%", "115%", "130%"))), 1):
        label(appearance, title).grid(row=row, column=0, sticky="w", padx=(0, 16), pady=6)
        picker = ttk.Combobox(appearance, textvariable=variable, values=values, state="readonly", width=12, font=("Segoe UI", -14))
        picker.grid(row=row, column=1, sticky="e", pady=6)
        app.preference_combos.append(picker)
    info = label(appearance, "System follows your Windows app theme. Appearance changes apply immediately and are saved for every project.", size=12, color=C["muted"], wraplength=500, justify="left")
    info.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(12, 0))
    appearance.bind("<Configure>", lambda event: info.configure(wraplength=max(250, event.width - 40)))

    startup = section(1, "Startup")
    for row, (title, variable) in enumerate((("Reopen the last project at startup", app.reopen_last_project), ("Remember window size and position", app.remember_window)), 1):
        check = ttk.Checkbutton(startup, text=title, variable=variable)
        check.grid(row=row, column=0, columnspan=2, sticky="w", pady=5)
        app.controls.append(check)
    label(startup, "These options take effect the next time you open the app. Restored windows stay on an available screen.", size=12, color=C["muted"], wraplength=500, justify="left").grid(row=3, column=0, columnspan=2, sticky="w", pady=(10, 0))

    reset = section(2, "Reset controls")
    for row, (title, description, action) in enumerate((("Reset appearance", "Restore System theme and 100% text size.", app.reset_appearance), ("Reset startup", "Restore the default startup preferences.", app.reset_startup)), 1):
        label(reset, description, size=13, color=C["muted"], wraplength=330, justify="left").grid(row=row, column=0, sticky="w", padx=(0, 12), pady=8)
        app.button(reset, title, action, style="Compact.TButton").grid(row=row, column=1, sticky="e", pady=8)
    app.settings_project_summary = tk.StringVar(value="Open a project to reset its exclusions and limits.")
    label(reset, textvariable=app.settings_project_summary, size=13, color=C["muted"], wraplength=330, justify="left").grid(row=3, column=0, sticky="w", padx=(0, 12), pady=8)
    app.reset_project_button = app.button(reset, "Reset project defaults", app.reset_project_settings, style="Compact.TButton")
    app.reset_project_button.grid(row=3, column=1, sticky="e", pady=8)
    label(reset, "Resets do not delete source files or exports. Appearance and startup resets keep all project profiles.", size=12, color=C["muted"], wraplength=500, justify="left").grid(row=4, column=0, columnspan=2, sticky="w", pady=(12, 0))
    viewport.bind_wheel()
