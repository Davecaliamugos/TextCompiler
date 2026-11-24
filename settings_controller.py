"""App-wide settings, startup behavior, and clearly scoped reset actions."""

import tkinter as tk
from tkinter import messagebox

from app_settings import clean_app_settings, clean_profile
from appearance import Appearance, system_theme


class SettingsController:
    def initialize_app_settings(self, saved):
        self.app_preferences = clean_app_settings(saved.get("app"))
        self.last_profile = clean_profile(saved)
        self.window_geometry = self.app_preferences["window"].copy()
        self.theme_choice = tk.StringVar(value=self.app_preferences["theme"])
        self.text_size_choice = tk.StringVar(value=f"{self.app_preferences['text_size']}%")
        self.reopen_last_project = tk.BooleanVar(value=self.app_preferences["reopen_last_project"])
        self.remember_window = tk.BooleanVar(value=self.app_preferences["remember_window"])
        self._updating_app_settings = False
        self.appearance = Appearance(self.root, self.theme_choice.get(), self.app_preferences["text_size"])
        return saved if self.reopen_last_project.get() else {"profiles": saved.get("profiles", {})}

    def enable_app_settings(self):
        for variable in (self.theme_choice, self.text_size_choice):
            variable.trace_add("write", self.appearance_changed)
        for variable in (self.reopen_last_project, self.remember_window):
            variable.trace_add("write", self.startup_changed)
        self._system_theme_id = self.root.after(2000, self.check_system_theme)
        self.root.bind("<Configure>", self.window_changed, add="+")

    def app_settings_snapshot(self):
        return clean_app_settings({"theme": self.theme_choice.get(), "text_size": int(self.text_size_choice.get().rstrip("%")), "reopen_last_project": self.reopen_last_project.get(), "remember_window": self.remember_window.get(), "window": self.window_geometry})

    def appearance_changed(self, *_):
        if self._updating_app_settings:
            return
        self.appearance.apply(self.theme_choice.get(), int(self.text_size_choice.get().rstrip("%")))
        self.refresh_summary()
        self.schedule_save()

    def startup_changed(self, *_):
        if not self._updating_app_settings:
            self.schedule_save()

    def check_system_theme(self):
        if self.theme_choice.get() == "System" and system_theme() != self.appearance.mode:
            self.appearance.apply("System", int(self.text_size_choice.get().rstrip("%")))
            self.refresh_summary()
        self._system_theme_id = self.root.after(2000, self.check_system_theme)

    def window_changed(self, event):
        if event.widget is self.root and self._settings_ready and self.remember_window.get():
            self.schedule_save()

    def capture_window(self):
        if not self.remember_window.get() or self.root.state() == "withdrawn":
            return
        maximized = self.root.state() == "zoomed"
        if not maximized:
            width, height = self.root.winfo_width(), self.root.winfo_height()
            if width >= 320 and height >= 240:
                self.window_geometry = {"width": width, "height": height, "x": self.root.winfo_x(), "y": self.root.winfo_y()}
        if self.window_geometry:
            self.window_geometry["maximized"] = maximized

    def reset_appearance(self):
        self._updating_app_settings = True
        self.theme_choice.set("System")
        self.text_size_choice.set("100%")
        self._updating_app_settings = False
        self.appearance_changed()
        self.status.set("Appearance reset. Project profiles are unchanged.")

    def reset_startup(self):
        self._updating_app_settings = True
        self.reopen_last_project.set(True)
        self.remember_window.set(True)
        self._updating_app_settings = False
        self.schedule_save()
        self.status.set("Startup preferences reset. Appearance and project profiles are unchanged.")

    def reset_project_settings(self):
        if self.busy or not self.active_source:
            return False
        confirmed = messagebox.askyesno("Reset current project defaults?", "Reset this project's exclusion rules, Git ignore preference, and size limits?\n\nThe source folder, output path, other project profiles, and app appearance will be kept.", parent=self.root)
        if not confirmed:
            return False
        self.restore_defaults()
        self.save_preferences()
        self.status.set("Current project defaults reset. Other profiles and app preferences are unchanged.")
        return True

    def go_back(self):
        self.show_page(self.last_workflow_page if self.current_page == 4 else max(0, self.current_page - 1))
