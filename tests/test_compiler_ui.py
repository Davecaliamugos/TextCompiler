from pathlib import Path
import tempfile
import time
import tkinter as tk
import unittest
from unittest.mock import patch

from compiler_ui import CompilerApp


class UiExportTests(unittest.TestCase):
    def test_content_viewer_is_read_only_and_hides_skipped_and_changed_files(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory)
            original = 'def greet():\n    return "hello"\n'
            (source / "main.py").write_text(original, encoding="utf-8")
            (source / ".env").write_text("MUST_NEVER_APPEAR", encoding="utf-8")
            root = tk.Tk()
            root.withdraw()
            app = CompilerApp(root, settings_path=self.preferences_path)
            try:
                app.activate_project(source)
                app.gitignore.set(False)
                app.show_page(2)
                self.wait_for_operation(root, app)
                panel = app.preview_panel
                def select(path):
                    item = next(item for item, entry in panel.rows.items() if entry.path == path)
                    panel.tree.selection_set(item)
                    panel.selected()
                    root.update()
                    deadline = time.monotonic() + 10
                    while getattr(app, "preview_content_pending", False) and time.monotonic() < deadline:
                        root.update()
                        time.sleep(.01)
                select("main.py")
                self.assertEqual(panel.viewer.text.get("1.0", "end-1c"), original)
                self.assertEqual(str(panel.viewer.text.cget("state")), "disabled")
                self.assertTrue(panel.viewer.text.tag_ranges("keyword"))
                panel.viewer.text.insert("end", "accidental edit")
                self.assertEqual((source / "main.py").read_text(), original)
                self.assertEqual(panel.viewer.text.get("1.0", "end-1c"), original)
                app.theme_choice.set("Dark")
                app.text_size_choice.set("130%")
                self.assertEqual(panel.viewer.text.get("1.0", "end-1c"), original)
                select(".env")
                self.assertEqual(panel.viewer.text.get("1.0", "end-1c"), "")
                (source / "main.py").write_text('password = "sensitive-real-fixture-value"\n')
                select("main.py")
                self.assertEqual(panel.viewer.text.get("1.0", "end-1c"), "")
                self.assertIn("credentials", panel.viewer.empty_detail.cget("text"))
                app.folder_rules.add("another-exclusion")
                self.assertIsNone(app.preview_signature)
                self.assertEqual(panel.viewer.text.get("1.0", "end-1c"), "")
            finally:
                app.close()

    def setUp(self):
        self.preferences = tempfile.TemporaryDirectory()
        self.addCleanup(self.preferences.cleanup)
        self.preferences_path = Path(self.preferences.name) / "preferences.json"

    def wait_for_operation(self, root, app):
        deadline = time.monotonic() + 15
        while app.busy and time.monotonic() < deadline:
            root.update()
            time.sleep(0.01)
        self.assertFalse(app.busy, "Background operation did not finish")

    def test_toggle_rule_and_export_from_window(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "project"
            source.mkdir()
            (source / "main.py").write_text("print('hello')", encoding="utf-8")
            (source / "notes.txt").write_text("user opted to include this", encoding="utf-8")
            (source / "package.json").write_text("HIDDEN_RULE_MUST_STILL_APPLY", encoding="utf-8")
            output = Path(directory) / "output.txt"
            root = tk.Tk()
            root.withdraw()
            try:
                app = CompilerApp(root, settings_path=self.preferences_path)
                app.source.set(str(source))
                app.output.set(str(output))
                app.file_rules.search.set("*.txt")
                app.file_rules.set_visible(False)
                self.assertIn("package.json", app.file_rules.active_rules())
                with patch("compiler_ui.messagebox.showerror") as errors:
                    app.start_export()
                    self.assertTrue(app.busy)
                    self.assertEqual(str(app.compile_button["state"]), "disabled")
                    deadline = time.monotonic() + 15
                    while app.busy and time.monotonic() < deadline:
                        root.update()
                        time.sleep(0.01)
                    self.assertFalse(app.busy, "UI export did not finish")
                    errors.assert_not_called()
                self.assertIn("2 files included", app.status.get())
                self.assertIn("user opted to include this", output.read_text(encoding="utf-8"))
                self.assertNotIn("HIDDEN_RULE_MUST_STILL_APPLY", output.read_text(encoding="utf-8"))
                self.assertEqual(str(app.open_button["state"]), "normal")
                self.assertEqual(app.current_page, 3)
                self.assertEqual(app.metrics[0].get(), "2")
                app.restore_defaults()
                self.assertIn("*.txt", app.file_rules.active_rules())
                self.assertEqual(app.file_rules.search.get(), "")
            finally:
                app.close()

    def test_navigation_validation_and_search_with_no_matches(self):
        root = tk.Tk()
        root.withdraw()
        app = CompilerApp(root, settings_path=self.preferences_path)
        try:
            with patch("compiler_ui.messagebox.showerror") as errors:
                app.next_page()
                errors.assert_called_once()
            self.assertEqual(app.current_page, 0)
            with tempfile.TemporaryDirectory() as directory:
                app.source.set(directory)
                app.output.set(str(Path(directory) / "output.txt"))
                app.next_page()
                self.assertEqual(app.current_page, 1)
                original = app.folder_rules.active_rules()
                app.folder_rules.search.set("no_matching_rule_12345")
                self.assertFalse(app.folder_rules.tree.get_children())
                app.folder_rules.set_visible(False)
                self.assertEqual(app.folder_rules.active_rules(), original)
                app.folder_rules.add("src/private")
                self.assertEqual(app.folder_rules.search.get(), "")
                self.assertIn("src/private", app.folder_rules.active_rules())
                app.next_page()
                self.assertEqual(app.current_page, 2)
                self.wait_for_operation(root, app)
                app.show_page(0)
                self.assertEqual(app.current_page, 0)
        finally:
            app.close()

    def test_export_failure_restores_controls(self):
        with tempfile.TemporaryDirectory() as directory:
            root = tk.Tk()
            root.withdraw()
            app = CompilerApp(root, settings_path=self.preferences_path)
            try:
                app.source.set(directory)
                app.output.set(str(Path(directory) / "output.txt"))
                with patch("compiler_ui.compile_tree", side_effect=PermissionError("Cannot write destination")), patch("compiler_ui.messagebox.showerror") as errors:
                    app.start_export()
                    deadline = time.monotonic() + 5
                    while app.busy and time.monotonic() < deadline:
                        root.update()
                        time.sleep(0.01)
                    self.assertFalse(app.busy)
                    errors.assert_called_once()
                self.assertEqual(str(app.compile_button["state"]), "normal")
                self.assertEqual(str(app.open_button["state"]), "disabled")
                self.assertIn("Cannot write destination", app.details.get("1.0", "end"))
            finally:
                app.close()

    def test_two_projects_keep_independent_settings_after_switch_and_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            first, second = Path(directory) / "one" / "app", Path(directory) / "two" / "app"
            first.mkdir(parents=True)
            second.mkdir(parents=True)
            root = tk.Tk()
            root.withdraw()
            app = CompilerApp(root, settings_path=self.preferences_path)
            self.assertTrue(app.activate_project(first))
            app.folder_rules.add("private-a")
            app.file_rules.add("*.csv")
            app.gitignore.set(False)
            app.file_mb.set("4")
            app.output.set(str(first / "custom-a.txt"))
            first_folders, first_files = app.folder_rules.snapshot(), app.file_rules.snapshot()
            self.assertTrue(app.activate_project(second))
            self.assertNotIn("private-a", app.folder_rules.active_rules())
            self.assertNotIn("*.csv", app.file_rules.active_rules())
            self.assertTrue(app.gitignore.get())
            self.assertEqual(app.file_mb.get(), "1")
            app.folder_rules.add("private-b")
            app.output.set(str(second / "custom-b.txt"))
            self.assertTrue(app.activate_project(first))
            self.assertEqual(app.folder_rules.snapshot(), first_folders)
            self.assertEqual(app.file_rules.snapshot(), first_files)
            self.assertFalse(app.gitignore.get())
            self.assertEqual(app.file_mb.get(), "4")
            self.assertEqual(Path(app.output.get()), first / "custom-a.txt")
            app.close()
            root = tk.Tk()
            root.withdraw()
            app = CompilerApp(root, settings_path=self.preferences_path)
            try:
                self.assertTrue(app.activate_project(second))
                self.assertIn("private-b", app.folder_rules.active_rules())
                self.assertNotIn("private-a", app.folder_rules.active_rules())
                self.assertEqual(Path(app.output.get()), second / "custom-b.txt")
                self.assertEqual(len(app.profile_picker["values"]), 2)
                self.assertTrue(app.activate_project(first))
                self.assertEqual(app.file_rules.snapshot(), first_files)
            finally:
                app.close()

    def test_preview_filters_preserve_results_and_rules_mark_snapshot_stale(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory)
            (source / "main.py").write_text("print('hello')", encoding="utf-8")
            (source / ".env").write_text("NEVER_DISPLAY_THIS", encoding="utf-8")
            root = tk.Tk()
            root.withdraw()
            app = CompilerApp(root, settings_path=self.preferences_path)
            try:
                app.activate_project(source)
                app.gitignore.set(False)
                app.show_page(2)
                self.wait_for_operation(root, app)
                self.assertEqual(app.preview_panel.result.included, 1)
                self.assertIsNotNone(app.preview_signature)
                app.preview_panel.filter.set("Skipped")
                self.assertEqual([entry.path for entry in app.preview_panel.rows.values()], [".env"])
                app.preview_panel.search.set("no-matches")
                self.assertFalse(app.preview_panel.rows)
                self.assertEqual(app.preview_panel.result.included, 1)
                app.file_rules.add("*.py")
                self.assertIsNone(app.preview_signature)
                app.start_preview()
                self.wait_for_operation(root, app)
                self.assertEqual(app.preview_panel.result.included, 0)
                self.assertFalse((source / "codebase.txt").exists())
            finally:
                app.close()

    def test_recent_project_search_opens_the_correct_profile(self):
        with tempfile.TemporaryDirectory() as directory:
            first, second = Path(directory) / "first" / "app", Path(directory) / "second" / "app"
            first.mkdir(parents=True)
            second.mkdir(parents=True)
            root = tk.Tk()
            root.withdraw()
            app = CompilerApp(root, settings_path=self.preferences_path)
            try:
                app.activate_project(first)
                app.folder_rules.add("private-first")
                app.activate_project(second)
                picker = app.profile_picker
                picker.open_dialog()
                picker.search.set("no project matches this")
                self.assertFalse(picker.sources)
                self.assertEqual(str(picker.open_button["state"]), "disabled")
                picker.search.set("first")
                self.assertEqual(list(picker.sources.values()), [str(first)])
                picker.open_selected()
                self.assertEqual(app.source.get(), str(first))
                self.assertIn("private-first", app.folder_rules.active_rules())
                self.assertEqual(app.profile_picker["values"][0], str(first))
                self.assertFalse(picker.dialog.winfo_exists())
            finally:
                app.close()

    def test_preferences_survive_restart_with_filtered_and_custom_rules(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory)
            original_output = source / "export.txt"
            original_output.write_text("Do not overwrite", encoding="utf-8")
            root = tk.Tk()
            root.withdraw()
            app = CompilerApp(root, settings_path=self.preferences_path)
            app.source.set(str(source))
            app.output.set(str(original_output))
            app.file_rules.search.set("*.txt")
            app.file_rules.set_visible(False)
            app.folder_rules.add("src/private")
            app.folder_rules.add("scratch")
            scratch = next(item for item in app.folder_rules.items if app.folder_rules.tree.set(item, "rule") == "scratch")
            app.folder_rules.toggle(scratch)
            app.gitignore.set(False)
            app.file_mb.set("3")
            app.total_mb.set("80")
            expected_folders = app.folder_rules.snapshot()
            expected_files = app.file_rules.snapshot()
            app.close()
            root = tk.Tk()
            root.withdraw()
            app = CompilerApp(root, settings_path=self.preferences_path)
            try:
                self.assertEqual(app.source.get(), str(source))
                self.assertEqual(app.folder_rules.snapshot(), expected_folders)
                self.assertEqual(app.file_rules.snapshot(), expected_files)
                self.assertFalse(app.gitignore.get())
                self.assertEqual((app.file_mb.get(), app.total_mb.get()), ("3", "80"))
                self.assertEqual(Path(app.output.get()), source / "export-2.txt")
                self.assertEqual(original_output.read_text(encoding="utf-8"), "Do not overwrite")
            finally:
                app.close()
