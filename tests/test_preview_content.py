from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from compile_codebase import PreviewEntry
from code_viewer import language_for, syntax_spans
from preview_content import MAX_DISPLAY_BYTES, MAX_DISPLAY_LINES, FileContent, PreviewUnavailable, read_preview_content


class ContentPreviewTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name) / "project"
        self.root.mkdir()

    def read(self, name, **options):
        return read_preview_content(self.root, PreviewEntry(name, True, "Included"), respect_gitignore=False, **options)

    def test_reads_utf8_without_modifying_file(self):
        path = self.root / "main.py"
        original = b"\xef\xbb\xbf" + "print('你好')\n".encode("utf-8")
        path.write_bytes(original)
        content = self.read("main.py")
        self.assertEqual(content.text, "print('你好')\n")
        self.assertEqual(content.total_bytes, len(original))
        self.assertFalse(content.truncated)
        self.assertEqual(path.read_bytes(), original)

    def test_skipped_and_protected_files_are_never_opened(self):
        with patch("preview_content.Path.open") as opened:
            with self.assertRaises(PreviewUnavailable):
                read_preview_content(self.root, PreviewEntry("main.py", False, "Skipped"))
            with self.assertRaises(PreviewUnavailable):
                self.read(".env")
            with self.assertRaises(PreviewUnavailable):
                self.read(".aws/config")
            opened.assert_not_called()

    def test_rechecks_credentials_even_beyond_display_limit(self):
        path = self.root / "config.py"
        path.write_text("value = 1\n", encoding="utf-8")
        self.assertIn("value", self.read("config.py").text)
        value = "sensitive-real-fixture-value"
        path.write_text("# ordinary source line\n" * 9000 + f'password = "{value}"\n', encoding="utf-8")
        with self.assertRaises(PreviewUnavailable) as blocked:
            self.read("config.py")
        self.assertIn("credentials", str(blocked.exception))
        self.assertNotIn(value, str(blocked.exception))

    def test_preview_is_bounded_and_reports_truncation(self):
        path = self.root / "long.py"
        path.write_text("print('safe')\n" * 10000, encoding="utf-8")
        content = self.read("long.py")
        self.assertTrue(content.truncated)
        self.assertEqual(content.total_lines, 10000)
        self.assertLessEqual(len(content.text.encode("utf-8")), MAX_DISPLAY_BYTES)
        self.assertLessEqual(len(content.text.splitlines()), MAX_DISPLAY_LINES)

    def test_current_exclusions_and_file_limits_are_enforced(self):
        path = self.root / "main.py"
        path.write_text("value = 1\n", encoding="utf-8")
        with self.assertRaises(PreviewUnavailable):
            self.read("main.py", file_rules=["*.py"])
        with self.assertRaises(PreviewUnavailable):
            self.read("main.py", max_file_bytes=2)
        (self.root / "build").mkdir()
        (self.root / "build" / "main.py").write_text("value = 1\n", encoding="utf-8")
        with self.assertRaises(PreviewUnavailable):
            self.read("build/main.py")

    def test_path_escape_and_binary_content_are_blocked(self):
        (self.root.parent / "outside.py").write_text("outside = True\n")
        with self.assertRaises(PreviewUnavailable):
            self.read("../outside.py")
        (self.root / "binary.py").write_bytes(b"a\0b")
        with self.assertRaises(PreviewUnavailable):
            self.read("binary.py")

    def test_linked_parent_is_blocked(self):
        target = self.root.parent / "outside"
        target.mkdir()
        (target / "main.py").write_text("outside = True\n")
        link = self.root / "linked"
        try:
            link.symlink_to(target, target_is_directory=True)
        except OSError:
            self.skipTest("This Windows account cannot create symbolic links")
        with self.assertRaises(PreviewUnavailable):
            self.read("linked/main.py")

    def test_html_and_python_syntax_colors_have_correct_roles(self):
        html = '<h1 class="title">Hello</h1>'
        html_roles = {role for _, _, role in syntax_spans(html, language_for("index.html"))}
        self.assertTrue({"tag", "attribute", "string"} <= html_roles)
        python = 'def greet():\n    return "hello" # comment\n'
        roles = {role for _, _, role in syntax_spans(python, language_for("main.py"))}
        self.assertTrue({"keyword", "function", "string", "comment"} <= roles)
