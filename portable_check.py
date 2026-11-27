"""End-to-end diagnostic, usable inside the packaged executable without Python."""

import json
from pathlib import Path
import sys
import tempfile
import time
import tkinter as tk
import traceback

from app_settings import asset_path, settings_path, is_installed, installed_settings_path
from app_info import BUILDER_CREDIT, VERSION
from appearance import DARK


def run_settings_check(report_path: Path) -> int:
    """Read-only diagnostic for installed storage, including the bundled runtime."""
    from app_settings import SettingsStore
    store = SettingsStore()
    preferences = store.load()
    report = {"installed": is_installed(), "path": str(store.path), "preferences": preferences, "error": store.load_error}
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return int(bool(store.load_error))


def run_self_test(app_class, report_path: Path) -> int:
    report = {"passed": False, "frozen": bool(getattr(sys, "frozen", False)), "checks": []}
    root = app = None
    dialogs = sys.modules[app_class.__module__].messagebox
    original_error, original_warning, original_confirm = dialogs.showerror, dialogs.showwarning, dialogs.askyesno
    errors = []
    dialogs.showerror = lambda title, message, **kwargs: errors.append(f"{title}: {message}")
    dialogs.showwarning = lambda title, message, **kwargs: errors.append(f"{title}: {message}")
    dialogs.askyesno = lambda *args, **kwargs: True
    try:
        assert asset_path("app.ico").is_file() and asset_path("app.png").is_file(), "Bundled icons are missing"
        if report["frozen"]:
            expected = installed_settings_path() if is_installed() else Path(sys.executable).resolve().parent / "codebase-compiler.settings.json"
            assert settings_path() == expected, "Preferences storage does not match the app edition"
        report["checks"].append("Bundled icons and portable preferences location")
        with tempfile.TemporaryDirectory(prefix="compiler-portable-check-") as temporary:
            workspace = Path(temporary)
            source = workspace / "Sample codebase"
            (source / "src").mkdir(parents=True)
            for number in range(499):
                (source / "src" / f"module{number:03}.py").write_text(f"value = {number}\n", encoding="utf-8")
            (source / "src" / "你好.py").write_text("print('unicode path')\n", encoding="utf-8")
            for name in ("node_modules/lib.js", "packages/lib.js", "private/hidden.py", ".env", "package.json"):
                path = source / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("MUST_STAY_EXCLUDED", encoding="utf-8")
            (source / "config.py").write_text('password = "sensitive-fixture-value"', encoding="utf-8")
            (source / "build").mkdir()
            (source / "build" / "include.py").write_text("BUILD_RULE_WAS_DISABLED", encoding="utf-8")
            (source / "notes.txt").write_text("TXT_RULE_WAS_DISABLED", encoding="utf-8")
            (source / "schema.sql").write_text("CREATE TABLE SQL_RULE_WAS_SKIPPED (id INTEGER);\n", encoding="utf-8")
            for name in ("scratch-one", "scratch-two"):
                (source / name).mkdir()
                (source / name / "hidden.py").write_text("MUST_STAY_EXCLUDED", encoding="utf-8")
            preferences = workspace / "preferences.json"
            destination = workspace / "export.txt"
            root = tk.Tk()
            root.withdraw()
            app = app_class(root, settings_path=preferences)
            app.show_page(4)
            app.theme_choice.set("Dark")
            app.text_size_choice.set("115%")
            assert app.details.cget("background") == DARK["surface"]
            assert not app.compile_button.winfo_manager()
            assert not app.next_button.winfo_manager()
            report["checks"].append("Settings page, live dark theme, and text scaling")
            assert app.builder_credit.cget("text") == BUILDER_CREDIT
            app.show_about()
            about_text = "\n".join(widget.cget("text") for frame in app.about_dialog.winfo_children() for widget in frame.winfo_children() if isinstance(widget, tk.Label))
            assert BUILDER_CREDIT in about_text and VERSION in about_text
            app.about_dialog.destroy()
            report["checks"].append("Builder credit and About information")
            app.source.set(str(source))
            app.output.set(str(destination))
            app.gitignore.set(False)
            app.file_mb.set("2")
            app.add_folder()
            folders = app.folder_picker
            deadline = time.monotonic() + 15
            while folders.loading and time.monotonic() < deadline:
                root.update()
                time.sleep(.01)
            assert not folders.loading
            choices = [item for item, value in folders.paths.items() if value in ("scratch-one", "scratch-two")]
            assert len(choices) == 2
            folders.toggle_items(choices)
            folders.apply()
            assert {"scratch-one", "scratch-two"} <= set(app.folder_rules.active_rules())
            assert "*.sql" in app.file_rules.active_rules()
            report["checks"].append("Multi-folder exclusion picker adds one batch, with SQL excluded by default")
            app.folder_rules.add("private")
            for rules, name in ((app.folder_rules, "build"), (app.file_rules, "*.txt")):
                item = next(item for item in rules.items if rules.tree.set(item, "rule") == name)
                rules.toggle(item)
            second = workspace / "Second project"
            second.mkdir()
            app.activate_project(second)
            assert "private" not in app.folder_rules.active_rules()
            assert "*.txt" in app.file_rules.active_rules() and app.gitignore.get()
            app.folder_rules.add("private-second")
            app.file_mb.set("5")
            picker = app.profile_picker
            picker.open_dialog()
            picker.search.set(str(source))
            assert list(picker.sources.values()) == [str(source)]
            picker.open_selected()
            assert app.source.get() == str(source)
            report["checks"].append("Recent-project search opens the matching profile")
            assert "private" in app.folder_rules.active_rules()
            assert "private-second" not in app.folder_rules.active_rules()
            assert "*.txt" not in app.file_rules.active_rules()
            reset_project = workspace / "Reset fixture"
            reset_project.mkdir()
            app.activate_project(reset_project)
            app.folder_rules.add("custom-reset-rule")
            reset_output = app.output.get()
            assert app.reset_project_settings()
            assert "custom-reset-rule" not in app.folder_rules.active_rules()
            assert app.output.get() == reset_output
            app.activate_project(source)
            original_rules = app.folder_rules.snapshot()
            app.reset_appearance()
            assert app.folder_rules.snapshot() == original_rules
            app.theme_choice.set("Dark")
            app.text_size_choice.set("115%")
            app.reopen_last_project.set(False)
            app.remember_window.set(False)
            app.reset_startup()
            assert app.reopen_last_project.get() and app.remember_window.get()
            assert app.folder_rules.snapshot() == original_rules
            report["checks"].append("Scoped resets keep export paths and other project profiles")
            app.close()
            root = app = None
            root = tk.Tk()
            root.withdraw()
            app = app_class(root, settings_path=preferences)
            assert app.source.get() == str(source)
            assert "private" in app.folder_rules.active_rules()
            assert "build" not in app.folder_rules.active_rules()
            assert "*.txt" not in app.file_rules.active_rules()
            assert app.file_mb.get() == "2" and not app.gitignore.get()
            assert app.icon_image.width() == 256
            assert app.theme_choice.get() == "Dark" and app.text_size_choice.get() == "115%"
            assert app.details.cget("background") == DARK["surface"]
            assert int(root.tk.splitlist(app.source_entry.cget("font"))[1]) == -15
            report["checks"].append("GUI startup and preferences restored after restart")
            app.activate_project(second)
            assert "private-second" in app.folder_rules.active_rules()
            assert app.file_mb.get() == "5" and app.gitignore.get()
            app.activate_project(source)
            assert app.file_mb.get() == "2" and not app.gitignore.get()
            report["checks"].append("Independent project profiles restored after switching and restarting")
            app.show_page(2)
            deadline = time.monotonic() + 30
            while app.busy and time.monotonic() < deadline:
                root.update()
                time.sleep(0.01)
            assert not app.busy and app.preview_panel.result is not None, "Preview did not finish"
            preview = app.preview_panel.result
            assert preview.included == 502
            assert not next(entry for entry in preview.entries if entry.path == "schema.sql").included
            assert "sensitive-fixture-value" not in repr(preview)
            app.preview_panel.filter.set("Included")
            app.preview_panel.search.set("你好")
            assert len(app.preview_panel.rows) == 1
            app.preview_panel.search.set("")
            app.preview_panel.filter.set("All")
            panel = app.preview_panel
            item = next(item for item, entry in panel.rows.items() if entry.path == "src/module000.py")
            panel.tree.selection_set(item)
            panel.selected()
            root.update()
            deadline = time.monotonic() + 15
            while getattr(app, "preview_content_pending", False) and time.monotonic() < deadline:
                root.update()
                time.sleep(.01)
            assert "value = 0" in panel.viewer.text.get("1.0", "end"), "Included code did not open"
            assert str(panel.viewer.text.cget("state")) == "disabled"
            blocked = next(item for item, entry in panel.rows.items() if entry.path == ".env")
            panel.tree.selection_set(blocked)
            panel.selected()
            assert panel.viewer.text.get("1.0", "end-1c") == "", "Skipped content must remain hidden"
            report["checks"].append("Explorer and read-only code viewer open included files while keeping skipped content hidden")
            app.start_export()
            deadline = time.monotonic() + 30
            while app.busy and time.monotonic() < deadline:
                root.update()
                time.sleep(0.01)
            assert not app.busy, "Export timed out"
            assert not errors, "; ".join(errors)
            text = destination.read_text(encoding="utf-8")
            assert app.metrics[0].get() == "502", app.status.get()
            assert "MUST_STAY_EXCLUDED" not in text and "sensitive-fixture-value" not in text
            assert "SQL_RULE_WAS_SKIPPED" not in text
            assert "TXT_RULE_WAS_DISABLED" in text and "BUILD_RULE_WAS_DISABLED" in text
            assert "你好.py" in text
            assert preview.estimated_bytes == destination.stat().st_size
            report["included"] = 502
            report["checks"].append("502-file GUI export matches preview counts and bytes, with credential protection")
            app.reopen_last_project.set(False)
            app.remember_window.set(False)
            app.close()
            root = app = None
            root = tk.Tk()
            root.withdraw()
            app = app_class(root, settings_path=preferences)
            assert app.source.get() == "" and str(source) in app.profile_picker["values"]
            assert app.theme_choice.get() == "Dark" and app.text_size_choice.get() == "115%"
            assert not app.remember_window.get()
            app.reopen_last_project.set(True)
            app.close()
            root = app = None
            root = tk.Tk()
            root.withdraw()
            app = app_class(root, settings_path=preferences)
            assert app.source.get() == str(source) and "private" in app.folder_rules.active_rules()
            report["checks"].append("Startup preferences persist without losing the last project or appearance")
            assert Path(app.output.get()) != destination and not Path(app.output.get()).exists()
            report["checks"].append("Restart suggests a fresh filename instead of overwriting the last export")
            app.close()
            root = app = None
            assert not errors, "; ".join(errors)
        report["passed"] = True
    except Exception:
        report["error"] = traceback.format_exc()
    finally:
        if root is not None:
            try:
                if app is not None:
                    root.after_cancel(app.poll_id)
                    if app._save_id is not None:
                        root.after_cancel(app._save_id)
                root.destroy()
            except tk.TclError:
                pass
        dialogs.showerror, dialogs.showwarning, dialogs.askyesno = original_error, original_warning, original_confirm
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0 if report["passed"] else 1
