import json
from pathlib import Path
import tempfile
import tkinter as tk
from tkinter import ttk
import unittest
from unittest.mock import Mock, patch

from appearance import DARK, LIGHT
from compiler_ui import CompilerApp
from window_state import clamp_geometry


class AppSettingsUiTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name)
        self.preferences = self.directory / "preferences.json"
        self.apps = []

    def open_app(self):
        root = tk.Tk()
        root.withdraw()
        app = CompilerApp(root, settings_path=self.preferences)
        self.apps.append(app)
        return app

    def close_app(self, app):
        app.close()
        self.apps.remove(app)

    def tearDown(self):
        for app in self.apps:
            app.close()

    def test_live_themes_and_text_size_cover_existing_and_new_dialogs(self):
        source = self.directory / "project"
        source.mkdir()
        app = self.open_app()
        app.activate_project(source)
        app.folder_rules.add("private")
        snapshot = app.folder_rules.snapshot()
        original_font = app.root.tk.splitlist(app.source_entry.cget("font"))
        for size in ("115%", "130%", "100%"):
            app.theme_choice.set("Dark")
            app.text_size_choice.set(size)
            self.assertEqual(app.root.cget("background"), DARK["bg"])
            self.assertEqual(app.source_entry.master.cget("background"), DARK["surface"])
            self.assertEqual(app.details.cget("background"), DARK["surface"])
            self.assertEqual(ttk.Style(app.root).lookup("Treeview", "foreground"), DARK["text"])
            self.assertEqual(int(app.root.tk.splitlist(app.source_entry.cget("font"))[1]), round(-13 * int(size.rstrip("%")) / 100))
            app.show_about()
            self.assertEqual(app.about_dialog.winfo_children()[0].cget("background"), DARK["surface"])
            app.theme_choice.set("Light")
            self.assertEqual(app.about_dialog.winfo_children()[0].cget("background"), LIGHT["surface"])
            app.about_dialog.destroy()
        self.assertEqual(app.root.tk.splitlist(app.source_entry.cget("font")), original_font)
        self.assertEqual(app.folder_rules.snapshot(), snapshot)
        app.theme_choice.set("Dark")
        app.profile_picker.open_dialog()
        picker = app.profile_picker
        self.assertEqual(picker.dialog.cget("background"), DARK["surface"])
        picker.dialog.destroy()
        app.show_page(4)
        app.root.update_idletasks()
        app.text_size_choice.set("130%")
        app.root.update_idletasks()
        self.assertGreater(app.settings_viewport.content.winfo_reqheight(), app.settings_viewport.canvas.winfo_height())
        self.assertTrue(app.settings_viewport.scrollbar.winfo_manager())

    def test_startup_blank_preserves_last_project_for_later_reopening(self):
        source = self.directory / "project"
        source.mkdir()
        app = self.open_app()
        app.activate_project(source)
        app.folder_rules.add("private")
        app.theme_choice.set("Dark")
        app.text_size_choice.set("115%")
        app.reopen_last_project.set(False)
        app.remember_window.set(False)
        self.close_app(app)
        app = self.open_app()
        self.assertEqual(app.source.get(), "")
        self.assertEqual(app.theme_choice.get(), "Dark")
        self.assertEqual(app.text_size_choice.get(), "115%")
        self.assertIn(str(source), app.profile_picker["values"])
        self.close_app(app)
        saved = json.loads(self.preferences.read_text(encoding="utf-8"))
        self.assertEqual(saved["source"], str(source))
        app = self.open_app()
        app.reopen_last_project.set(True)
        self.close_app(app)
        app = self.open_app()
        self.assertEqual(app.source.get(), str(source))
        self.assertIn("private", app.folder_rules.active_rules())
        self.assertEqual(app.theme_choice.get(), "Dark")

    def test_switches_and_navigation_survive_theme_scaling_and_busy_state(self):
        app = self.open_app()
        app.show_page(4)
        callbacks = Mock()
        app.root.report_callback_exception = callbacks
        switch = app.startup_switches[0]
        self.assertIsInstance(switch, tk.Checkbutton)
        self.assertTrue(app.reopen_last_project.get())
        switch.invoke()
        self.assertFalse(app.reopen_last_project.get())
        width = int(app.root.tk.call("image", "width", switch.cget("image")))
        for theme in ("Dark", "Light", "Dark"):
            app.theme_choice.set(theme)
            app.text_size_choice.set("130%")
            app.root.update_idletasks()
            self.assertGreater(int(app.root.tk.call("image", "width", switch.cget("image"))), width)
            self.assertFalse(app.reopen_last_project.get())
            app.text_size_choice.set("100%")
        app.set_busy(True)
        switch.invoke()
        self.assertFalse(app.reopen_last_project.get())
        app.set_busy(False)
        switch.invoke()
        self.assertTrue(app.reopen_last_project.get())
        app.show_page(1)
        self.assertTrue(app.nav_buttons[1].selected)
        self.assertFalse(app.settings_button.selected)
        app.theme_choice.set("Light")
        self.assertEqual(app.nav_buttons[1].button.cget("foreground"), LIGHT["text"])
        callbacks.assert_not_called()

    def test_scoped_resets_preserve_other_projects_and_export_paths(self):
        first, second = self.directory / "first", self.directory / "second"
        first.mkdir()
        second.mkdir()
        app = self.open_app()
        app.activate_project(first)
        app.folder_rules.add("custom-first")
        output = app.output.get()
        app.activate_project(second)
        app.folder_rules.add("custom-second")
        second_rules = app.folder_rules.snapshot()
        app.activate_project(first)
        app.theme_choice.set("Dark")
        app.text_size_choice.set("130%")
        app.reopen_last_project.set(False)
        app.remember_window.set(False)
        with patch("settings_controller.messagebox.askyesno", return_value=False):
            self.assertFalse(app.reset_project_settings())
            self.assertIn("custom-first", app.folder_rules.active_rules())
        with patch("settings_controller.messagebox.askyesno", return_value=True):
            self.assertTrue(app.reset_project_settings())
        self.assertNotIn("custom-first", app.folder_rules.active_rules())
        self.assertEqual(app.output.get(), output)
        self.assertEqual(app.theme_choice.get(), "Dark")
        app.reset_appearance()
        self.assertEqual((app.theme_choice.get(), app.text_size_choice.get()), ("System", "100%"))
        self.assertFalse(app.reopen_last_project.get())
        app.reset_startup()
        self.assertTrue(app.reopen_last_project.get())
        self.assertTrue(app.remember_window.get())
        app.activate_project(second)
        self.assertEqual(app.folder_rules.snapshot(), second_rules)

    def test_system_theme_follows_os_without_changing_saved_selection(self):
        reader = Mock(return_value="Light")
        with patch("appearance.system_theme", reader), patch("settings_controller.system_theme", reader):
            app = self.open_app()
            self.assertEqual(app.appearance.mode, "Light")
            reader.return_value = "Dark"
            app.root.after_cancel(app._system_theme_id)
            app.check_system_theme()
            self.assertEqual(app.appearance.mode, "Dark")
            self.assertEqual(app.theme_choice.get(), "System")
            app.theme_choice.set("Light")
            app.root.after_cancel(app._system_theme_id)
            app.check_system_theme()
            self.assertEqual(app.appearance.mode, "Light")
            app.save_preferences()
            self.assertEqual(json.loads(self.preferences.read_text())["app"]["theme"], "Light")

    def test_window_restore_clamps_disconnected_monitors_and_sizes(self):
        saved = {"width": 6000, "height": 5000, "x": 50000, "y": -50000, "maximized": True}
        geometry, _ = clamp_geometry(saved, (0, 0, 1366, 728))
        self.assertGreaterEqual(geometry["x"], 0)
        self.assertGreaterEqual(geometry["y"], 0)
        self.assertLessEqual(geometry["x"] + geometry["width"], 1366)
        self.assertLessEqual(geometry["y"] + geometry["height"] + 40, 728)
        self.assertTrue(geometry["maximized"])
        geometry, _ = clamp_geometry({"x": -1800, "y": 20, "width": 1000, "height": 740}, (-1920, 0, 0, 1080))
        self.assertLess(geometry["x"], 0)
        self.assertGreaterEqual(geometry["x"], -1920)

    def test_theme_text_and_primary_actions_have_readable_contrast(self):
        def luminance(color):
            channels = [int(color[index:index + 2], 16) / 255 for index in (1, 3, 5)]
            channels = [value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4 for value in channels]
            return sum(value * weight for value, weight in zip(channels, (0.2126, 0.7152, 0.0722)))
        for palette in (LIGHT, DARK):
            pairs = [(palette[key], palette["surface"]) for key in ("text", "muted", "accent", "green", "error")]
            pairs.extend(((palette["sidebar_text"], palette["sidebar"]), ("#ffffff", palette["primary"]), (palette["text"], palette["tint"])))
            for foreground, background in pairs:
                light, dark = sorted((luminance(foreground), luminance(background)), reverse=True)
                self.assertGreaterEqual((light + 0.05) / (dark + 0.05), 4.5, (foreground, background))
