from pathlib import Path
import tempfile
import unittest

from compile_codebase import compile_tree, preview_tree


class PreviewTests(unittest.TestCase):
    def test_preview_matches_export_without_creating_output_directories(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source"
            source.mkdir()
            (source / "main.py").write_text("print('你好')\n", encoding="utf-8")
            (source / "notes.txt").write_text("excluded", encoding="utf-8")
            (source / "settings.py").write_text('password = "THIS_VALUE_MUST_NOT_APPEAR"', encoding="utf-8")
            (source / "raw.data").write_bytes(b"a\0b")
            (source / "node_modules").mkdir()
            (source / "node_modules" / "lib.js").write_text("not traversed", encoding="utf-8")
            output = root / "new-output-folder" / "export.txt"
            preview = preview_tree(source, output, respect_gitignore=False)
            self.assertFalse(output.parent.exists())
            entries = {entry.path: entry for entry in preview.entries}
            self.assertTrue(entries["main.py"].included)
            self.assertEqual(entries["settings.py"].reason, "possible credentials")
            self.assertEqual(entries["raw.data"].reason, "binary file")
            self.assertEqual(entries["node_modules"].kind, "folder")
            self.assertNotIn("node_modules/lib.js", entries)
            self.assertNotIn("THIS_VALUE_MUST_NOT_APPEAR", repr(preview))
            export = compile_tree(source, output, respect_gitignore=False)
            self.assertEqual(preview.included, export.included)
            self.assertEqual(preview.skipped, export.skipped)
            self.assertEqual(preview.estimated_bytes, output.stat().st_size)

    def test_budget_matches_export_decisions(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory)
            (source / "a.py").write_text("x = 1", encoding="utf-8")
            (source / "b.py").write_text("y = 2", encoding="utf-8")
            output = source / "output.txt"
            preview = preview_tree(source, output, max_total_bytes=200, respect_gitignore=False)
            export = compile_tree(source, output, max_total_bytes=200, respect_gitignore=False)
            self.assertEqual(preview.included, 1)
            self.assertEqual(preview.skipped, export.skipped)
            self.assertEqual(preview.estimated_bytes, output.stat().st_size)

    def test_export_rechecks_files_modified_after_preview(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory)
            path = source / "main.py"
            path.write_text("value = 123", encoding="utf-8")
            output = source / "output.txt"
            self.assertEqual(preview_tree(source, output, respect_gitignore=False).included, 1)
            path.write_text('password = "changed-sensitive-value"', encoding="utf-8")
            export = compile_tree(source, output, respect_gitignore=False)
            self.assertEqual(export.included, 0)
            self.assertNotIn("changed-sensitive-value", output.read_text(encoding="utf-8"))
