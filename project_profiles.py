"""Project switching and independent exclusion profiles for the desktop UI."""

from pathlib import Path
from tkinter import messagebox

from app_settings import next_export_path, project_key
from compile_codebase import DEFAULT_FILE_RULES, DEFAULT_FOLDER_RULES


class ProjectProfiles:
    def initialize_profiles(self, saved):
        self.profiles = saved.get("profiles", {}).copy()
        self.active_source = saved.get("source", "")
        self.active_project_key = project_key(self.active_source) if self.active_source else ""

    def current_profile(self):
        output = self.output.get().strip()
        if output:
            output = str(Path(output).absolute())
        return {
            "source": self.active_source or self.source.get().strip(), "output": output,
            "folder_rules": self.folder_rules.snapshot(), "file_rules": self.file_rules.snapshot(),
            "respect_gitignore": self.gitignore.get(), "file_mb": self.file_mb.get(), "total_mb": self.total_mb.get(),
        }

    def remember_current_profile(self):
        if not self.active_project_key:
            self.refresh_project_choices()
            return self.last_profile.copy()
        profile = self.current_profile()
        if self.active_project_key:
            self.profiles.pop(self.active_project_key, None)
            self.profiles[self.active_project_key] = profile.copy()
            self.last_profile = profile.copy()
        self.refresh_project_choices()
        return profile

    def refresh_project_choices(self):
        if hasattr(self, "profile_picker"):
            values = [profile["source"] for profile in reversed(list(self.profiles.values()))]
            self.profile_picker.configure(values=values)
            self.profile_choice.set(self.active_source or "Select a saved project…")

    def select_saved_project(self, _event=None):
        selected = self.profile_choice.get()
        if not self.activate_project(selected):
            self.profile_choice.set(self.active_source or "Select a saved project…")

    def source_changed(self, *_):
        if not self._settings_ready:
            return
        source = self.source.get().strip()
        try:
            if source and Path(source).is_dir() and project_key(source) != self.active_project_key:
                self.activate_project(source)
                return
        except (ValueError, OSError):
            pass
        self.invalidate_preview()
        self.schedule_save()

    def activate_project(self, source):
        if self.busy:
            return False
        source = str(source).strip()
        try:
            if not source or not Path(source).is_dir():
                raise ValueError("This project folder is unavailable. Browse to its new location.")
            source = str(Path(source).absolute())
            key = project_key(source)
        except (OSError, ValueError) as error:
            messagebox.showerror("Project unavailable", str(error), parent=self.root)
            return False
        if key == self.active_project_key:
            return True
        if self.active_project_key:
            self.profiles[self.active_project_key] = self.current_profile()
        profile = self.profiles.get(key, {})
        self._settings_ready = False
        try:
            self.active_source, self.active_project_key = source, key
            self.source.set(source)
            destination = profile.get("output") or str(Path(source) / "codebase.txt")
            self.output.set(str(next_export_path(Path(destination))))
            self.folder_rules.reset(DEFAULT_FOLDER_RULES)
            self.folder_rules.restore(profile.get("folder_rules", {}))
            self.file_rules.reset(DEFAULT_FILE_RULES)
            self.file_rules.restore(profile.get("file_rules", {}))
            self.gitignore.set(profile.get("respect_gitignore", True))
            self.file_mb.set(profile.get("file_mb", "1"))
            self.total_mb.set(profile.get("total_mb", "50"))
        finally:
            self._settings_ready = True
        self.profiles.pop(key, None)
        self.profiles[key] = self.current_profile()
        self.refresh_project_choices()
        self.last_output = None
        for button in (self.open_button, self.reveal_button):
            button.configure(state="disabled")
        for metric in self.metrics:
            metric.set("—")
        self.show_details("Your export summary will appear here after compilation.")
        self.preview_panel.clear()
        self.preview_panel.search.set("")
        self.preview_panel.filter.set("All")
        self.invalidate_preview()
        self.status.set("Project profile loaded. Exclusions and output preferences save automatically for this folder.")
        self.schedule_save()
        return True
