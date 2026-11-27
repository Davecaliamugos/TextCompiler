"""Modern desktop interface for Codebase Compiler, using built-in Tkinter."""

from __future__ import annotations

import os
from pathlib import Path
import queue
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from compile_codebase import DEFAULT_FILE_RULES, DEFAULT_FOLDER_RULES, Result, compile_tree
from app_settings import SettingsStore, asset_path, next_export_path
from app_info import APP_NAME, BUILDER_CREDIT, VERSION
from ui_components import COLORS, label
from ui_layout import ModernLayout
from preview_controller import PreviewController
from project_profiles import ProjectProfiles
from settings_controller import SettingsController
from window_state import restore_position
from folder_picker import FolderExclusionPicker, folder_rules_from_paths


class CompilerApp(ModernLayout, PreviewController, ProjectProfiles, SettingsController):
    def __init__(self, root, *, settings_path: Path | None = None):
        self.root = root
        self.settings_store = SettingsStore(settings_path)
        saved = self.settings_store.load()
        saved = self.initialize_app_settings(saved)
        self.initialize_profiles(saved)
        self._settings_ready = False
        self._save_id = None
        self.source = tk.StringVar(value=saved.get("source", ""))
        destination = saved.get("output", "")
        if destination:
            try:
                destination = str(next_export_path(Path(destination)))
            except (OSError, ValueError):
                destination = ""
        self.output = tk.StringVar(value=destination)
        self.file_mb = tk.StringVar(value=saved.get("file_mb", "1"))
        self.total_mb = tk.StringVar(value=saved.get("total_mb", "50"))
        self.gitignore = tk.BooleanVar(value=saved.get("respect_gitignore", True))
        self.pattern = tk.StringVar()
        self.status = tk.StringVar(value="Select a project folder to begin.")
        self.events = queue.Queue()
        self.busy = False
        self.job_kind = "export"
        self.preview_signature = None
        self.last_output = None
        self.controls = []
        self.current_page = 0
        self.last_workflow_page = 0
        self.apply_icon()
        self.build_layout()
        self.folder_rules.restore(saved.get("folder_rules", {}))
        self.file_rules.restore(saved.get("file_rules", {}))
        self._settings_ready = True
        self.source.trace_add("write", self.source_changed)
        for var in (self.output, self.file_mb, self.total_mb, self.gitignore):
            var.trace_add("write", self.settings_changed)
        self.refresh_project_choices()
        self.enable_app_settings()
        if self.settings_store.load_error:
            self.status.set("Saved preferences could not be read. Using defaults; your next changes will be saved.")
        elif self.source.get():
            self.status.set("Last project and exclusions restored. Review your settings, then compile.")
            if not Path(self.source.get()).is_dir():
                self.status.set("Your last folder is unavailable. Choose its new location on the Project screen.")
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.update_idletasks()
        restore_position(root, self.initial_window_geometry)
        self.appearance.apply_to(root)
        self.poll_id = root.after(100, self.poll)

    def apply_icon(self):
        try:
            self.icon_image = tk.PhotoImage(file=str(asset_path("app.png")))
            self.root.iconphoto(True, self.icon_image)
            self.brand_image = self.icon_image.subsample(8, 8)
            if os.name == "nt":
                self.root.iconbitmap(str(asset_path("app.ico")))
        except tk.TclError:
            self.brand_image = None

    def on_rules_changed(self):
        self.refresh_summary()
        self.invalidate_preview()
        self.schedule_save()

    def schedule_save(self, *_):
        if not self._settings_ready:
            return
        if self._save_id is not None:
            self.root.after_cancel(self._save_id)
        self._save_id = self.root.after(450, self.save_preferences)

    def save_preferences(self):
        if self._save_id is not None:
            self.root.after_cancel(self._save_id)
            self._save_id = None
        profile = self.remember_current_profile()
        self.capture_window()
        ok = self.settings_store.save({**profile, "profiles": self.profiles, "app": self.app_settings_snapshot()})
        if not ok:
            self.status.set(f"Preferences could not be saved. Check access to {self.settings_store.path.parent}.")
        return ok

    def button(self, parent, text, command, **kwargs):
        button = ttk.Button(parent, text=text, command=command, **kwargs)
        self.controls.append(button)
        return button

    def show_about(self):
        existing = getattr(self, "about_dialog", None)
        if existing is not None and existing.winfo_exists():
            existing.lift()
            existing.focus_set()
            return
        dialog = tk.Toplevel(self.root)
        self.about_dialog = dialog
        dialog.title(f"About {APP_NAME}")
        dialog.transient(self.root)
        dialog.resizable(False, False)
        frame = tk.Frame(dialog, bg="white", padx=28, pady=24)
        frame.pack(fill="both", expand=True)
        if getattr(self, "brand_image", None):
            tk.Label(frame, image=self.brand_image, bg="white", bd=0).pack(anchor="w", pady=(0, 14))
        label(frame, APP_NAME, size=23, bold=True).pack(anchor="w")
        label(frame, f"Version {VERSION}  ·  Windows desktop app", size=12, color=COLORS["muted"]).pack(anchor="w", pady=(5, 20))
        label(frame, BUILDER_CREDIT, size=19, bold=True, color=COLORS["accent"]).pack(anchor="w")
        label(frame, "Combine your codebase into one readable text file, with configurable exclusions and local processing.", size=14, color=COLORS["muted"], wraplength=350, justify="left").pack(anchor="w", pady=(12, 22))
        ttk.Button(frame, text="Close", command=dialog.destroy).pack(anchor="e")
        dialog.bind("<Escape>", lambda event: dialog.destroy())
        self.appearance.apply_to(dialog)

    def browse_source(self):
        previous = Path(self.source.get().strip()) if self.source.get().strip() else None
        initial = {"initialdir": str(previous)} if previous and previous.is_dir() else {}
        selected = filedialog.askdirectory(parent=self.root, title="Choose a codebase folder", mustexist=True, **initial)
        if selected:
            self.activate_project(selected)

    def browse_output(self):
        current = Path(self.output.get().strip()) if self.output.get().strip() else Path(self.source.get().strip() or Path.cwd()) / "codebase.txt"
        selected = filedialog.asksaveasfilename(parent=self.root, title="Choose a new export file", initialdir=str(current.parent), initialfile=current.name, defaultextension=".txt", filetypes=[("Text file", "*.txt")], confirmoverwrite=False)
        if selected:
            self.output.set(selected)

    def add_folder(self):
        if self.busy:
            return
        source = Path(self.source.get().strip()).resolve()
        if not self.source.get().strip() or not source.is_dir():
            self.show_page(0)
            messagebox.showerror("Choose a project first", "Select a valid codebase folder on the Project screen first.", parent=self.root)
            return
        existing = getattr(self, "folder_picker", None)
        if existing is not None and existing.winfo_exists():
            existing.lift()
            return
        self.folder_picker = FolderExclusionPicker(self.root, source, self.folder_rules.active_rules(), lambda paths: self.add_folder_paths(paths, source))

    def add_folder_paths(self, paths, expected_source=None):
        if self.busy:
            return False
        try:
            source = Path(self.source.get().strip()).resolve(strict=True)
            if expected_source is not None and source != expected_source:
                raise ValueError("The selected project changed. Reopen the folder picker.")
            rules = folder_rules_from_paths(source, paths)
            if not rules:
                return False
        except (OSError, ValueError) as error:
            messagebox.showerror("Check selected folders", str(error), parent=self.root)
            return False
        self.folder_rules.add_many(rules)
        self.exclusion_tabs.select(0)
        self.status.set(f"Added {len(rules)} folder exclusion{'s' if len(rules) != 1 else ''} to this project.")
        return True

    def add_pattern(self):
        if not self.busy:
            self.file_rules.add(self.pattern.get())
            self.pattern.set("")

    def choose_exclusion(self):
        if self.exclusion_tabs.index("current") == 0:
            self.add_folder()
            return
        dialog = tk.Toplevel(self.root)
        dialog.title("Add a file exclusion")
        dialog.transient(self.root)
        dialog.resizable(False, False)
        frame = tk.Frame(dialog, bg="white", padx=24, pady=22)
        frame.pack(fill="both", expand=True)
        label(frame, "Exclude files by name or pattern", size=19, bold=True).pack(anchor="w", pady=(0, 14))
        entry = ttk.Entry(frame, textvariable=self.pattern, width=40, font=("Segoe UI", -14))
        entry.pack(fill="x")
        label(frame, "Examples: *.csv, README.md, docs/*.md", size=12, color=COLORS["muted"]).pack(anchor="w", pady=(8, 18))

        def add():
            if self.pattern.get().strip().strip("/\\"):
                self.add_pattern()
                dialog.destroy()

        buttons = tk.Frame(frame, bg="white")
        buttons.pack(fill="x")
        ttk.Button(buttons, text="Add exclusion", style="Accent.TButton", command=add).pack(side="right")
        ttk.Button(buttons, text="Cancel", command=dialog.destroy).pack(side="right", padx=8)
        dialog.bind("<Return>", lambda event: add())
        dialog.bind("<Escape>", lambda event: dialog.destroy())
        dialog.grab_set()
        self.appearance.apply_to(dialog)
        entry.focus_set()

    def restore_defaults(self):
        self.folder_rules.reset(DEFAULT_FOLDER_RULES)
        self.file_rules.reset(DEFAULT_FILE_RULES)
        self.gitignore.set(True)
        self.file_mb.set("1")
        self.total_mb.set("50")
        self.status.set("Recommended exclusions and size limits restored. Secret protection stays on.")

    def open_limits(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Export size limits")
        dialog.transient(self.root)
        dialog.resizable(False, False)
        dialog.configure(bg="white")
        frame = tk.Frame(dialog, bg="white", padx=24, pady=22)
        frame.pack(fill="both", expand=True)
        label(frame, "Export size limits", size=20, bold=True).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 15))
        for row, (text, var) in enumerate((("Maximum per file (MiB)", self.file_mb), ("Maximum export (MiB)", self.total_mb)), 1):
            label(frame, text).grid(row=row, column=0, sticky="w", padx=(0, 18), pady=7)
            ttk.Entry(frame, textvariable=var, width=10, font=("Segoe UI", -14)).grid(row=row, column=1, pady=7)
        label(frame, "Files over these limits are skipped and reported.", size=12, color=COLORS["muted"]).grid(row=3, column=0, columnspan=2, sticky="w", pady=(12, 18))
        ttk.Button(frame, text="Done", style="Accent.TButton", command=dialog.destroy).grid(row=4, column=1, sticky="e")
        dialog.bind("<Escape>", lambda event: dialog.destroy())
        dialog.grab_set()
        self.appearance.apply_to(dialog)

    def show_details(self, text):
        self.details.configure(state="normal")
        self.details.delete("1.0", "end")
        self.details.insert("1.0", text)
        self.details.configure(state="disabled")

    def set_busy(self, busy):
        self.busy = busy
        for widget in self.controls + self.nav_buttons:
            widget.configure(state="disabled" if busy else "normal")
        self.profile_picker.configure(state="disabled" if busy else "readonly")
        for picker in self.preference_combos:
            picker.configure(state="disabled" if busy else "readonly")
        self.folder_rules.set_enabled(not busy)
        self.file_rules.set_enabled(not busy)
        for button in (self.open_button, self.reveal_button):
            button.configure(state="normal" if not busy and self.last_output else "disabled")
        self.compile_button.configure(text=("Scanning…" if self.job_kind == "preview" else "Exporting…") if busy else "Export text file")
        if busy:
            if self.job_kind == "preview":
                self.preview_progress.pack(side="left", padx=(8, 0))
            (self.preview_progress if self.job_kind == "preview" else self.progress_bar).start(12)
        else:
            self.progress_bar.stop()
            self.preview_progress.stop()
            self.preview_progress.pack_forget()
            self.back_button.configure(state="disabled" if self.current_page == 0 else "normal")
            self.refresh_summary()

    def validate_project(self):
        try:
            if not self.source.get().strip() or not Path(self.source.get().strip()).is_dir():
                raise ValueError("Choose a valid codebase folder.")
            if not self.output.get().strip():
                self.browse_output()
                if not self.output.get().strip():
                    return False
            output = Path(self.output.get().strip()).absolute()
            if output.suffix.lower() != ".txt":
                raise ValueError("Choose an output filename ending in .txt.")
            if output.exists():
                raise ValueError("That output file already exists. Choose a new filename with Save as.")
        except (ValueError, OSError) as error:
            self.show_page(0)
            self.status.set(str(error))
            messagebox.showerror("Check your project", str(error), parent=self.root)
            return False
        return True

    def start_export(self):
        if self.busy or not self.validate_project():
            return
        try:
            options = self.export_options()
        except ValueError as error:
            messagebox.showerror("Check size limits", str(error), parent=self.root)
            return
        source = Path(self.source.get().strip())
        output = Path(self.output.get().strip()).absolute()
        self.save_preferences()
        self.show_page(3)
        self.export_viewport.canvas.yview_moveto(0)
        self.job_kind = "export"
        self.set_busy(True)
        for metric in self.metrics:
            metric.set("—")
        self.status.set("Starting export…")
        self.show_details("Reading source files. Your codebase stays unchanged.\n\nThis window will update when the export finishes.")

        def worker():
            try:
                result = compile_tree(source, output, progress=lambda text: self.events.put(("progress", text)), **options)
                self.events.put(("done", result))
            except Exception as error:
                self.events.put(("error", str(error)))

        threading.Thread(target=worker, daemon=True).start()

    def poll(self):
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "progress":
                    self.status.set(value)
                elif kind == "error":
                    self.set_busy(False)
                    self.status.set("Export failed. Review the message below and try again.")
                    self.show_details(value)
                    messagebox.showerror("Export failed", value, parent=self.root)
                elif kind == "done":
                    self.finished(value)
                elif kind == "preview_done":
                    self.preview_finished(*value)
                elif kind == "preview_error":
                    self.preview_failed(value)
                elif kind == "preview_content":
                    self.preview_content_finished(*value)
        except queue.Empty:
            pass
        self.poll_id = self.root.after(100, self.poll)

    def finished(self, result: Result):
        self.last_output = result.output
        self.set_busy(False)
        partial = result.skipped["total size limit"] > 0 or result.skipped["file size limit"] > 0
        self.status.set(f"{'Export saved with size exclusions' if partial else 'Export saved'}: {result.included:,} files included.")
        self.metrics[0].set(f"{result.included:,}")
        self.metrics[2].set(f"{sum(result.skipped.values()):,}")
        try:
            size = result.output.stat().st_size
            self.metrics[1].set(f"{size / 1024 / 1024:.1f} MiB" if size >= 1024 * 1024 else f"{size / 1024:.1f} KiB")
        except OSError:
            self.metrics[1].set("Unavailable")
        lines = ["SAVED TO", str(result.output), "", "EXCLUSIONS"]
        lines.extend(f"{count:,}  ·  {reason}" for reason, count in sorted(result.skipped.items()))
        if not result.skipped:
            lines.append("No exclusions were encountered.")
        lines.extend(["", "Skipped directory counts refer to whole folder trees."])
        lines.extend("Warning: " + warning for warning in result.warnings)
        lines.extend(["", "Review before sharing; automatic secret detection cannot catch every sensitive value."])
        if self.settings_store.save_error:
            lines.extend(["", f"Preferences could not be saved to {self.settings_store.path}."])
        self.show_details("\n".join(lines))

    def open_output(self):
        if self.last_output:
            self.open_path(self.last_output)

    def open_folder(self):
        if self.last_output:
            self.open_path(self.last_output.parent)

    def open_path(self, path):
        try:
            os.startfile(str(path))
        except OSError as error:
            messagebox.showerror("Could not open path", str(error), parent=self.root)

    def close(self):
        if self.busy:
            messagebox.showinfo("Operation in progress", "Please wait for the current scan or export to finish before closing.", parent=self.root)
        else:
            if not self.save_preferences():
                messagebox.showwarning("Preferences not saved", f"Your export is unaffected, but preferences could not be saved to:\n{self.settings_store.path}\n\nCheck write access to this folder.\n{self.settings_store.save_error}", parent=self.root)
            self.root.after_cancel(self.poll_id)
            self.root.after_cancel(self._system_theme_id)
            self._settings_ready = False
            self.root.update_idletasks()
            self.root.destroy()


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--settings-check":
        from portable_check import run_settings_check
        raise SystemExit(run_settings_check(Path(sys.argv[2])))
    if len(sys.argv) == 3 and sys.argv[1] == "--self-test":
        from portable_check import run_self_test
        raise SystemExit(run_self_test(CompilerApp, Path(sys.argv[2])))
    if os.name == "nt":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("CodebaseCompiler.Desktop.1")
    root = tk.Tk()
    CompilerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
