from pathlib import Path
import tempfile
import time
import tkinter as tk
import unittest
from unittest.mock import patch

from app_settings import SettingsStore, project_key
from compiler_ui import CompilerApp
from compile_codebase import DEFAULT_FILE_RULES, compile_tree, preview_tree
from folder_picker import folder_rules_from_paths, list_project_folders


class FolderBatchTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.source = self.root / "project"
        for name in ("docs", "assets", "src/private", "node_modules", ".git"):
            (self.source / name).mkdir(parents=True, exist_ok=True)
        self.preferences = self.root / "preferences.json"

    def test_batch_validation_rejects_root_outside_and_missing_before_applying(self):
        self.assertEqual(folder_rules_from_paths(self.source, [self.source / "docs", self.source / "assets", self.source / "docs"]), ["docs", "assets"])
        for invalid in (self.source, self.root, self.source / "missing", self.source / ".git", self.source / "docs" / ".."):
            with self.assertRaises((OSError, ValueError)):
                folder_rules_from_paths(self.source, [self.source / "docs", invalid])

    def test_folder_listing_is_one_level_and_marks_existing_exclusions(self):
        rows = list_project_folders(self.source, existing_rules=["node_modules", "assets"])
        indexed = {path: skipped for _, path, skipped in rows}
        self.assertTrue(indexed["node_modules"])
        self.assertTrue(indexed[".git"])
        self.assertTrue(indexed["assets"])
        self.assertFalse(indexed["docs"])
        self.assertNotIn("src/private", indexed)
        self.assertEqual(list_project_folders(self.source, "src")[0][1], "src/private")

    def test_sql_is_excluded_by_default_and_can_be_kept(self):
        (self.source / "schema.SQL").write_text("CREATE TABLE sample (id INTEGER);\n")
        (self.source / "main.py").write_text("value = 1\n")
        output = self.root / "export.txt"
        preview = preview_tree(self.source, output, respect_gitignore=False)
        sql = next(entry for entry in preview.entries if entry.path == "schema.SQL")
        self.assertFalse(sql.included)
        result = compile_tree(self.source, output, respect_gitignore=False)
        self.assertEqual(result.included, 1)
        self.assertNotIn("CREATE TABLE", output.read_text())
        kept = preview_tree(self.source, file_rules=[rule for rule in DEFAULT_FILE_RULES if rule != "*.sql"], respect_gitignore=False)
        self.assertTrue(next(entry for entry in kept.entries if entry.path == "schema.SQL").included)

    def open_app(self):
        root = tk.Tk()
        root.withdraw()
        app = CompilerApp(root, settings_path=self.preferences)
        return root, app

    def wait_picker(self, root, picker):
        deadline = time.monotonic() + 10
        while picker.loading and time.monotonic() < deadline:
            root.update()
            time.sleep(.01)
        self.assertFalse(picker.loading, "Folder loading did not finish")

    def test_picker_keeps_choices_across_levels_and_applies_as_a_batch(self):
        root, app = self.open_app()
        try:
            app.activate_project(self.source)
            app.add_folder()
            picker = app.folder_picker
            self.wait_picker(root, picker)
            items = {path: item for item, path in picker.paths.items()}
            picker.toggle_items([items["docs"], items["assets"]])
            picker.load_children(items["src"])
            self.wait_picker(root, picker)
            nested = next(item for item, path in picker.paths.items() if path == "src/private")
            picker.tree.selection_set(nested)
            picker.toggle_selected()
            self.assertEqual(picker.checked, {"docs", "assets", "src/private"})
            picker.apply()
            self.assertFalse(picker.winfo_exists())
            self.assertTrue({"docs", "assets", "src/private"} <= set(app.folder_rules.active_rules()))
            self.assertIn("3 folder exclusions", app.status.get())
            before = app.folder_rules.snapshot()
            with patch("compiler_ui.messagebox.showerror") as errors:
                self.assertFalse(app.add_folder_paths([self.source / "src", self.root]))
                errors.assert_called_once()
            self.assertEqual(app.folder_rules.snapshot(), before)
            app.add_folder()
            picker = app.folder_picker
            self.wait_picker(root, picker)
            src = next(item for item, path in picker.paths.items() if path == "src")
            picker.toggle_items([src])
            picker.destroy()
            self.assertEqual(app.folder_rules.snapshot(), before)
        finally:
            app.close()

    def test_older_profiles_inherit_sql_default_and_explicit_keep_survives(self):
        second = self.root / "second"
        second.mkdir()
        SettingsStore(self.preferences).save({"source": str(self.source), "file_rules": {"*.txt": False}, "profiles": {project_key(str(second)): {"source": str(second), "file_rules": {"*.SQL": False}}}})
        root, app = self.open_app()
        try:
            self.assertIn("*.sql", app.file_rules.active_rules())
            app.activate_project(second)
            self.assertNotIn("*.sql", app.file_rules.active_rules())
            app.activate_project(self.source)
            self.assertIn("*.sql", app.file_rules.active_rules())
        finally:
            app.close()
