import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import app_settings
from app_settings import SettingsStore, clean_preferences, clean_app_settings, DEFAULT_APP_SETTINGS, project_key


class PreferencesTests(unittest.TestCase):
    def test_frozen_settings_live_beside_exe_not_extraction_folder(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            with patch.object(app_settings.sys, "frozen", True, create=True), patch.object(app_settings.sys, "executable", str(base / "portable" / "Compiler.exe")), patch.object(app_settings.sys, "_MEIPASS", str(base / "extracted"), create=True):
                self.assertEqual(app_settings.settings_path(), (base / "portable" / app_settings.SETTINGS_FILENAME).resolve())
                self.assertEqual(app_settings.asset_path("app.ico"), base / "extracted" / "assets" / "app.ico")

    def test_atomic_save_failure_keeps_existing_preferences(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "preferences.json"
            store = SettingsStore(path)
            self.assertTrue(store.save({"source": "original"}))
            with patch("app_settings.os.replace", side_effect=PermissionError("read only")):
                self.assertFalse(store.save({"source": "changed"}))
            self.assertEqual(json.loads(path.read_text())["source"], "original")
            self.assertIn("read only", store.save_error)
            self.assertEqual([p.name for p in Path(directory).iterdir()], ["preferences.json"])

    def test_corrupt_and_invalid_preferences_fall_back(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "preferences.json"
            path.write_text("not json", encoding="utf-8")
            store = SettingsStore(path)
            self.assertEqual(store.load(), {})
            self.assertTrue(store.load_error)
        cleaned = clean_preferences({"source": ["invalid"], "output": "bad\0path", "folder_rules": {"node_modules": False, "wrong": "false"}, "file_mb": "nan", "total_mb": -1, "respect_gitignore": "false"})
        self.assertEqual(cleaned, {"version": 3, "folder_rules": {"node_modules": False}, "profiles": {}, "app": DEFAULT_APP_SETTINGS})

    def test_version_one_migrates_without_losing_exclusion_choices(self):
        with tempfile.TemporaryDirectory() as directory:
            old = {"version": 1, "source": directory, "output": str(Path(directory) / "result.txt"), "folder_rules": {"build": False, "private": True}, "file_rules": {"*.txt": False}, "file_mb": "3", "respect_gitignore": False}
            migrated = clean_preferences(old)
            profile = migrated["profiles"][project_key(directory)]
            self.assertEqual(profile["folder_rules"], old["folder_rules"])
            self.assertEqual(profile["file_rules"], old["file_rules"])
            self.assertEqual(profile["output"], old["output"])
            self.assertFalse(profile["respect_gitignore"])
            self.assertEqual(migrated["version"], 3)

    def test_invalid_app_preferences_fall_back_without_touching_profiles(self):
        self.assertEqual(clean_app_settings({"theme": "invalid", "text_size": True, "reopen_last_project": "false", "remember_window": 0, "window": {"width": 10}}), DEFAULT_APP_SETTINGS)
        valid = clean_app_settings({"theme": "Dark", "text_size": 130, "reopen_last_project": False, "remember_window": False, "window": {"width": 1100, "height": 700, "x": -1500, "y": 10, "maximized": True}})
        self.assertEqual(valid["theme"], "Dark")
        self.assertEqual(valid["window"]["x"], -1500)
        self.assertFalse(valid["reopen_last_project"])

    def test_installed_storage_is_separate_and_legacy_import_never_overwrites(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            program = base / "program"
            program.mkdir()
            (program / app_settings.INSTALL_MARKER).write_text("installed", encoding="utf-8")
            legacy = program / app_settings.SETTINGS_FILENAME
            legacy.write_text(json.dumps({"source": str(base), "app": {"theme": "Dark"}}), encoding="utf-8")
            # Replace the mapping rather than clearing/repopulating the process
            # environment: Windows drops empty Git config values on repopulation.
            with patch.object(app_settings.sys, "frozen", True, create=True), patch.object(app_settings.sys, "executable", str(program / "Compiler.exe")), patch.object(app_settings.os, "environ", {"LOCALAPPDATA": str(base / "local")}):
                expected = base / "local" / "Codebase Compiler" / "User Data" / app_settings.SETTINGS_FILENAME
                self.assertEqual(app_settings.settings_path(), expected)
                store = SettingsStore()
                self.assertEqual(store.load()["app"]["theme"], "Dark")
                self.assertTrue(expected.exists())
                self.assertTrue(legacy.exists())
                self.assertTrue(store.save({"source": str(base), "app": {"theme": "Light"}}))
                self.assertEqual(SettingsStore().load()["app"]["theme"], "Light")
                self.assertEqual(json.loads(legacy.read_text())["app"]["theme"], "Dark")
