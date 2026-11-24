"""Three-screen layout for the compiler desktop interface."""

from pathlib import Path
import tkinter as tk
from tkinter import ttk

from compile_codebase import DEFAULT_FILE_RULES, DEFAULT_FOLDER_RULES
from app_info import APP_NAME, AUTHOR, BUILDER_CREDIT
from ui_components import COLORS as C, RuleList, card, configure_theme, label
from preview_panel import PreviewPanel
from project_picker import ProjectPicker
from scrollable_page import ScrollablePage
from settings_page import build_settings
from window_state import configure_window


class ModernLayout:
    def build_layout(self):
        root = self.root
        root.title(f"{APP_NAME} — by {AUTHOR}")
        self.initial_window_geometry = configure_window(root, self.app_preferences)
        root.configure(bg=C["bg"])
        configure_theme(root)
        root.columnconfigure(1, weight=1)
        root.rowconfigure(0, weight=1)
        sidebar = tk.Frame(root, bg=C["sidebar"], width=200, padx=16, pady=24, highlightthickness=0)
        sidebar.grid(row=0, column=0, sticky="ns")
        sidebar.grid_propagate(False)
        sidebar.columnconfigure(0, weight=1)
        sidebar.rowconfigure(3, weight=1)
        brand = tk.Frame(sidebar, bg=C["sidebar"])
        brand.grid(row=0, column=0, sticky="ew", padx=6, pady=(0, 28))
        if getattr(self, "brand_image", None):
            tk.Label(brand, image=self.brand_image, bg=C["sidebar"], bd=0).pack(side="left", padx=(0, 10))
        else:
            label(brand, "{ }", size=20, bold=True, color=C["accent"]).pack(side="left", padx=(0, 10))
        label(brand, "Codebase\nCompiler", size=15, bold=True, justify="left").pack(side="left")
        nav = tk.Frame(sidebar, bg=C["sidebar"])
        nav.grid(row=1, column=0, sticky="ew")
        self.nav_buttons = []
        for index, name in enumerate(("Project", "Exclusions", "File preview", "Export")):
            button = tk.Button(nav, text=name, command=lambda page=index: self.show_page(page), font=("Segoe UI", -14), anchor="w", padx=14, pady=11, relief="flat", bd=0, bg=C["sidebar"], fg=C["sidebar_text"], activebackground=C["sidebar_selected"], activeforeground=C["accent"], cursor="hand2", highlightthickness=1, highlightbackground=C["sidebar"], highlightcolor=C["accent"])
            button.pack(fill="x", pady=2)
            self.nav_buttons.append(button)
        self.settings_button = tk.Button(sidebar, text="Settings", command=lambda: self.show_page(4), font=("Segoe UI", -14), anchor="w", padx=14, pady=11, relief="flat", bd=0, bg=C["sidebar"], fg=C["sidebar_text"], activebackground=C["sidebar_selected"], activeforeground=C["accent"], cursor="hand2", highlightthickness=1, highlightbackground=C["sidebar"], highlightcolor=C["accent"])
        self.settings_button.grid(row=4, column=0, sticky="ew", pady=(0, 12))
        self.controls.append(self.settings_button)
        tk.Frame(sidebar, bg=C["border"], height=1).grid(row=5, column=0, sticky="ew", padx=8, pady=(0, 14))
        label(sidebar, "Local processing", size=12, color=C["muted"]).grid(row=6, column=0, sticky="w", padx=8)
        self.builder_credit = label(sidebar, BUILDER_CREDIT, size=12, color=C["sidebar_text"])
        self.builder_credit.grid(row=7, column=0, sticky="w", padx=8, pady=(8, 0))
        about = tk.Button(sidebar, text="About", command=self.show_about, font=("Segoe UI", -13), relief="flat", bd=0, bg=C["sidebar"], fg=C["accent"], activebackground=C["sidebar_selected"], activeforeground=C["accent"], anchor="w", cursor="hand2", padx=0, pady=6, highlightthickness=1, highlightbackground=C["sidebar"], highlightcolor=C["accent"])
        about.grid(row=8, column=0, sticky="w", padx=7, pady=(2, 0))

        main = tk.Frame(root, bg=C["bg"], padx=32, pady=28)
        main.grid(row=0, column=1, sticky="nsew")
        main.columnconfigure(0, weight=1)
        main.rowconfigure(3, weight=1)
        self.page_title = tk.StringVar()
        self.page_description = tk.StringVar()
        label(main, textvariable=self.page_title, size=24, bold=True).grid(row=1, column=0, sticky="w", pady=(0, 6))
        self.description_label = label(main, textvariable=self.page_description, size=14, color=C["muted"], justify="left")
        self.description_label.grid(row=2, column=0, sticky="ew", pady=(0, 24))
        self.page_host = tk.Frame(main, bg=C["bg"])
        self.page_host.grid(row=3, column=0, sticky="nsew")
        self.page_host.columnconfigure(0, weight=1)
        self.page_host.rowconfigure(0, weight=1)
        self.pages = [tk.Frame(self.page_host, bg=C["bg"]) for _ in range(5)]
        for page in self.pages:
            page.grid(row=0, column=0, sticky="nsew")
            page.columnconfigure(0, weight=1)
        self.build_project(self.pages[0])
        self.build_exclusions(self.pages[1])
        self.build_preview(self.pages[2])
        self.build_export(self.pages[3])
        build_settings(self, self.pages[4])

        footer = tk.Frame(main, bg=C["bg"])
        footer.grid(row=4, column=0, sticky="ew", pady=(12, 0))
        tk.Frame(footer, bg=C["border"], height=1).pack(fill="x", pady=(0, 8))
        row = tk.Frame(footer, bg=C["bg"])
        row.pack(fill="x")
        self.back_button = ttk.Button(row, text="Back", command=self.go_back)
        self.back_button.pack(side="left")
        self.next_button = ttk.Button(row, text="Review exclusions", style="Accent.TButton", command=self.next_page)
        self.next_button.pack(side="right")
        self.compile_button = ttk.Button(row, text="Export text file", style="Accent.TButton", command=self.start_export)
        self.controls.extend((self.back_button, self.next_button, self.compile_button))
        self.status_label = label(footer, textvariable=self.status, size=12, color=C["muted"], justify="left")
        self.status_label.pack(fill="x", pady=(6, 0))
        self.source.trace_add("write", lambda *_: self.refresh_summary())
        self.output.trace_add("write", lambda *_: self.refresh_summary())
        root.bind("<Control-o>", lambda event: self.shortcut(self.browse_source))
        root.bind("<Control-Return>", lambda event: self.shortcut(self.start_export))
        for index in range(4):
            root.bind(f"<Alt-Key-{index + 1}>", lambda event, page=index: self.show_page(page))
        main.bind("<Configure>", self.resize_text)
        self.show_page(0)
        self.refresh_summary()

    def build_project(self, page):
        page.rowconfigure(0, weight=1)
        self.project_viewport = ScrollablePage(page)
        self.project_viewport.grid(row=0, column=0, sticky="nsew")
        page = self.project_viewport.content
        self.project_name = tk.StringVar(value="No project selected")
        self.profile_choice = tk.StringVar(value="Select a saved project…")
        border, form = card(page, padding=24)
        border.grid(row=0, column=0, sticky="ew")
        form.columnconfigure(0, weight=1)
        label(form, "Project folder", size=16, bold=True).grid(row=0, column=0, sticky="w")
        self.profile_picker = ProjectPicker(form, textvariable=self.profile_choice, command=self.select_saved_project)
        self.profile_picker.grid(row=0, column=1, sticky="e", pady=(0, 4))
        label(form, "Choose the root folder of the codebase.", size=13, color=C["muted"]).grid(row=1, column=0, columnspan=2, sticky="w", pady=(4, 14))
        self.source_entry = ttk.Entry(form, textvariable=self.source, font=("Consolas", -13))
        self.source_entry.grid(row=2, column=0, sticky="ew", padx=(0, 10))
        self.button(form, "Browse…", self.browse_source).grid(row=2, column=1, sticky="ew")
        self.source_hint = tk.StringVar(value="Choose a folder or open a recent project.")
        self.source_hint_label = label(form, textvariable=self.source_hint, size=12, color=C["muted"], justify="left")
        self.source_hint_label.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        tk.Frame(form, bg=C["border"], height=1).grid(row=4, column=0, columnspan=2, sticky="ew", pady=24)
        label(form, "Export file", size=16, bold=True).grid(row=5, column=0, columnspan=2, sticky="w")
        label(form, "Save the combined source files as a single text file.", size=13, color=C["muted"]).grid(row=6, column=0, columnspan=2, sticky="w", pady=(6, 14))
        self.output_entry = ttk.Entry(form, textvariable=self.output, font=("Consolas", -13))
        self.output_entry.grid(row=7, column=0, sticky="ew", padx=(0, 10))
        self.button(form, "Save as…", self.browse_output).grid(row=7, column=1, sticky="ew")
        self.output_hint = tk.StringVar(value="Use a new .txt filename. Existing exports are kept.")
        self.output_hint_label = label(form, textvariable=self.output_hint, size=12, color=C["muted"], justify="left")
        self.output_hint_label.grid(row=8, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self.controls.extend((self.source_entry, self.output_entry))
        self.project_note = label(page, "Exclusions and export settings are saved separately for each project.", size=13, color=C["muted"], wraplength=580, justify="left")
        self.project_note.grid(row=1, column=0, sticky="ew", pady=(14, 0))
        self.project_viewport.bind_wheel()

    def build_exclusions(self, page):
        page.rowconfigure(0, weight=1)
        border, inner = card(page, padding=14)
        border.grid(row=0, column=0, sticky="nsew")
        inner.columnconfigure(0, weight=1)
        inner.rowconfigure(0, weight=1)
        tabs = ttk.Notebook(inner)
        tabs.grid(row=0, column=0, sticky="nsew")
        self.exclusion_tabs = tabs
        folders, files = tk.Frame(tabs, bg="white"), tk.Frame(tabs, bg="white")
        tabs.add(folders, text="Folders")
        tabs.add(files, text="Files & types")
        for tab in (folders, files):
            tab.columnconfigure(0, weight=1)
            tab.rowconfigure(0, weight=1)
        self.folder_rules = RuleList(folders, DEFAULT_FOLDER_RULES, self.on_rules_changed)
        self.folder_rules.grid(row=0, column=0, sticky="nsew")
        self.file_rules = RuleList(files, DEFAULT_FILE_RULES, self.on_rules_changed)
        self.file_rules.grid(row=0, column=0, sticky="nsew")
        self.file_rules.tree.heading("rule", text="Filename or pattern")
        options = tk.Frame(page, bg=C["bg"])
        options.grid(row=1, column=0, sticky="ew", pady=10)
        git = ttk.Checkbutton(options, text="Respect .gitignore", variable=self.gitignore)
        git.pack(side="left")
        self.controls.append(git)
        self.add_exclusion_button = self.button(options, "+ Folder", self.choose_exclusion, style="Compact.TButton")
        self.add_exclusion_button.pack(side="left", padx=8)
        tabs.bind("<<NotebookTabChanged>>", lambda event: self.add_exclusion_button.configure(text="+ Folder" if tabs.index("current") == 0 else "+ File rule"))
        self.button(options, "Restore defaults", self.restore_defaults).pack(side="right")
        self.button(options, "Size limits", self.open_limits).pack(side="right", padx=8)

    def build_preview(self, page):
        page.rowconfigure(1, weight=1)
        toolbar = tk.Frame(page, bg=C["bg"])
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        self.button(toolbar, "Refresh preview", self.start_preview, style="Compact.TButton").pack(side="left")
        label(toolbar, textvariable=self.project_name, size=12, bold=True, color=C["muted"]).pack(side="left", padx=12)
        self.preview_progress = ttk.Progressbar(toolbar, mode="indeterminate", length=140)
        self.preview_progress.pack(side="right")
        border, inner = card(page, padding=14)
        border.grid(row=1, column=0, sticky="nsew")
        self.preview_panel = PreviewPanel(inner)
        self.preview_panel.pack(fill="both", expand=True)
        self.preview_hint = tk.StringVar(value="Open this screen after choosing a project to scan its files.")
        self.preview_hint_label = label(page, textvariable=self.preview_hint, size=12, color=C["muted"], justify="left")
        self.preview_hint_label.grid(row=2, column=0, sticky="ew", pady=(10, 0))

    def build_export(self, page):
        page.rowconfigure(0, weight=1)
        self.export_viewport = ScrollablePage(page)
        self.export_viewport.grid(row=0, column=0, sticky="nsew")
        page = self.export_viewport.content
        page.rowconfigure(2, weight=1)
        border, inner = card(page, padding=18)
        border.grid(row=0, column=0, sticky="ew")
        inner.columnconfigure(0, weight=1)
        self.summary_source = tk.StringVar(value="No project selected")
        self.summary_output = tk.StringVar(value="Choose an export destination on the Project screen.")
        self.summary_rules = tk.StringVar()
        label(inner, textvariable=self.summary_source, size=20, bold=True).grid(row=1, column=0, sticky="w", pady=(0, 4))
        label(inner, textvariable=self.summary_rules, size=12, color=C["muted"]).grid(row=2, column=0, sticky="w")
        self.output_label = label(inner, textvariable=self.summary_output, size=12, color=C["muted"], justify="left")
        self.output_label.grid(row=3, column=0, sticky="ew", pady=(8, 0))
        self.progress_bar = ttk.Progressbar(inner, mode="indeterminate")
        self.progress_bar.grid(row=4, column=0, sticky="ew", pady=(10, 0))
        metrics = tk.Frame(page, bg=C["bg"])
        metrics.grid(row=1, column=0, sticky="ew", pady=12)
        self.metrics = []
        for column, title in enumerate(("Files included", "Export size", "Skipped items")):
            metrics.columnconfigure(column, weight=1, uniform="metrics")
            border, inner = card(metrics, padding=12)
            border.grid(row=0, column=column, sticky="ew", padx=(0, 10 if column < 2 else 0))
            var = tk.StringVar(value="—")
            self.metrics.append(var)
            label(inner, textvariable=var, size=23, bold=True).pack(anchor="w")
            label(inner, title, size=12, color=C["muted"]).pack(anchor="w", pady=(4, 0))
        border, inner = card(page, padding=14)
        border.grid(row=2, column=0, sticky="nsew")
        inner.columnconfigure(0, weight=1)
        inner.rowconfigure(1, weight=1)
        label(inner, "Export activity", size=14, bold=True).grid(row=0, column=0, sticky="w", pady=(0, 10))
        self.details = tk.Text(inner, height=3, wrap="word", font=("Segoe UI", -13), background="white", foreground=C["muted"], relief="flat", borderwidth=0, highlightthickness=0, state="disabled", padx=2, pady=2)
        self.details.grid(row=1, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(inner, orient="vertical", command=self.details.yview)
        scroll.grid(row=1, column=1, sticky="ns")
        self.details.configure(yscrollcommand=scroll.set)
        actions = tk.Frame(page, bg=C["bg"])
        actions.grid(row=3, column=0, sticky="ew", pady=(12, 0))
        self.open_button = ttk.Button(actions, text="Open exported file", command=self.open_output, state="disabled")
        self.open_button.pack(side="left")
        self.reveal_button = ttk.Button(actions, text="Open folder", command=self.open_folder, state="disabled")
        self.reveal_button.pack(side="left", padx=8)
        self.show_details("Your export summary will appear here.\n\nEach source file gets its own path label. No project code is executed.")
        self.export_viewport.bind_wheel()

    def resize_text(self, event):
        width = max(300, event.width - 60)
        self.description_label.configure(wraplength=width)
        if hasattr(self, "status_label"):
            self.status_label.configure(wraplength=width)
        if hasattr(self, "output_label"):
            self.output_label.configure(wraplength=max(250, width - 42))
            self.preview_hint_label.configure(wraplength=width)
            self.source_hint_label.configure(wraplength=max(250, width - 50))
            self.output_hint_label.configure(wraplength=max(250, width - 50))
            self.project_note.configure(wraplength=max(250, width - 20))

    def refresh_summary(self):
        source = self.source.get().strip()
        name = (Path(source).name or source) if source else "No project selected"
        self.project_name.set(name if len(name) <= 45 else name[:42] + "…")
        if hasattr(self, "summary_source"):
            self.summary_source.set(self.project_name.get() if source else "No project selected")
            destination = self.output.get().strip()
            if len(destination) > 110:
                destination = destination[:40] + "…" + destination[-65:]
            self.summary_output.set("Save to: " + destination if destination else "Choose an export destination on the Project screen.")
            self.summary_rules.set(f"{len(self.folder_rules.active_rules())} folder rules  ·  {len(self.file_rules.active_rules())} file rules  ·  Secret protection on")
        if hasattr(self, "source_hint"):
            self.update_project_fields()
        if hasattr(self, "settings_project_summary"):
            self.settings_project_summary.set(f"Current project: {name}. Reset exclusions and size limits." if self.active_source else "Open a project to reset its exclusions and limits.")
            self.reset_project_button.configure(state="normal" if self.active_source and not self.busy else "disabled")

    def update_project_fields(self):
        source, output = self.source.get().strip(), self.output.get().strip()
        try:
            source_ok = bool(source) and Path(source).is_dir()
            output_ok = bool(output) and Path(output).suffix.lower() == ".txt" and not Path(output).exists()
        except (OSError, ValueError):
            source_ok = output_ok = False
        self.source_hint.set(f"Project profile: {self.project_name.get()}" if source_ok else "Folder not found. Browse to an existing project." if source else "Choose a folder or open a recent project.")
        self.source_hint_label.configure(fg=C["error"] if source and not source_ok else C["muted"])
        hint = "Use a new .txt filename. Existing exports are kept."
        if output and not output_ok:
            hint = "Choose a new filename ending in .txt; existing files cannot be overwritten."
        self.output_hint.set(hint)
        self.output_hint_label.configure(fg=C["error"] if output and not output_ok else C["muted"])
        if hasattr(self, "next_button") and self.current_page == 0 and not self.busy:
            self.next_button.configure(state="normal" if source_ok and output_ok else "disabled")

    def show_page(self, page):
        if self.busy:
            return "break"
        page = max(0, min(4, page))
        if page < 4:
            self.last_workflow_page = page
        self.current_page = page
        self.pages[page].tkraise()
        titles = ("Project", "Exclusions", "File preview", "Export", "Settings")
        descriptions = ("Select a codebase and choose where to save the export.", "Choose which folders and file types to skip.", "Review included files, skipped items, and exclusion reasons.", "Export the selected source files to a text file.", "Customize app appearance and startup behavior. Changes save automatically.")
        self.page_title.set(titles[page])
        self.page_description.set(descriptions[page])
        for index, button in enumerate(self.nav_buttons):
            button.configure(bg=C["sidebar_selected"] if index == page else C["sidebar"], fg=C["accent"] if index == page else C["sidebar_text"], font=("Segoe UI", -14, "bold" if index == page else "normal"))
        self.settings_button.configure(bg=C["sidebar_selected"] if page == 4 else C["sidebar"], fg=C["accent"] if page == 4 else C["sidebar_text"], font=("Segoe UI", -14, "bold" if page == 4 else "normal"))
        self.back_button.configure(state="disabled" if page == 0 else "normal")
        self.compile_button.pack_forget()
        self.next_button.pack_forget()
        if page != 4:
            (self.compile_button if page == 3 else self.next_button).pack(side="right")
        if page < 3:
            self.next_button.configure(text=("Review exclusions", "Preview files", "Review export")[page], state="normal")
        if page == 0:
            self.update_project_fields()
        if page == 2 and self._settings_ready and self.preview_signature != self.scan_signature():
            self.start_preview(silent=True)
        self.appearance.apply_to(self.root)
        return "break"

    def next_page(self):
        if self.current_page == 0 and not self.validate_project():
            return
        self.show_page(self.current_page + 1)

    def shortcut(self, command):
        if not self.busy:
            command()
        return "break"
