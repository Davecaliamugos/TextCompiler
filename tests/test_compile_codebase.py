from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from compile_codebase import compile_tree, preview_tree


class CompileTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "source"
        self.root.mkdir()
        self.output = Path(self.temp.name) / "export.txt"

    def put(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def test_500_files_and_exclusions(self):
        for number in range(500):
            self.put(f"src/module{number:03}.py", f"value = {number}\n")
        for name in ("node_modules/lib/index.js", "packages/lib/index.js", ".env", ".env.local", "notes.txt", "package.json", "secrets.json", "private/data.csv"):
            self.put(name, "EXCLUDED_CONTENT")
        self.put("settings.py", 'password = "super-sensitive-value"')
        self.put("data.unknown", "a\0b")
        result = compile_tree(self.root, self.output, exclude=["private"])
        text = self.output.read_text(encoding="utf-8")
        self.assertEqual(result.included, 500)
        self.assertEqual(text.count("FILE: src/module"), 500)
        self.assertIn("value = 499", text)
        self.assertNotIn("EXCLUDED_CONTENT", text)
        self.assertNotIn("super-sensitive-value", text)
        self.assertEqual(result.skipped["possible credentials"], 1)
        self.assertEqual(result.skipped["binary file"], 1)

    def test_size_encoding_and_existing_output(self):
        self.put("large.py", "x" * 200)
        self.put("small.py", "x = 1")
        (self.root / "legacy.py").write_bytes(b"\xff\xfeinvalid")
        result = compile_tree(self.root, self.output, max_file_bytes=100)
        self.assertEqual(result.included, 1)
        self.assertEqual(result.skipped["file size limit"], 1)
        self.assertEqual(result.skipped["non-UTF-8 file"], 1)
        original = self.output.read_bytes()
        with self.assertRaises(ValueError):
            compile_tree(self.root, self.output)
        self.assertEqual(self.output.read_bytes(), original)

    def test_total_limit_is_reported(self):
        self.put("main.js", "console.log('hello');")
        result = compile_tree(self.root, self.output, max_total_bytes=1)
        self.assertEqual(result.included, 0)
        self.assertEqual(result.skipped["total size limit"], 1)

    def test_optional_rules_can_be_disabled_but_credentials_stay_protected(self):
        for name in ("node_modules/lib.js", "notes.txt", "package.json"):
            self.put(name, "safe content")
        for name in (".env.local", "private.key", ".aws/config", "credentials.json", "codebase-compiler.settings.json", ".codebase-compiler.settings.pending.tmp"):
            self.put(name, "MUST_NOT_EXPORT")
        self.put("settings.py", 'password = "sensitive-real-value"')
        result = compile_tree(self.root, self.output, folder_rules=[], file_rules=[], respect_gitignore=False)
        text = self.output.read_text(encoding="utf-8")
        self.assertEqual(result.included, 3)
        self.assertIn("FILE: node_modules/lib.js", text)
        self.assertIn("FILE: notes.txt", text)
        self.assertNotIn("MUST_NOT_EXPORT", text)
        self.assertNotIn("sensitive-real-value", text)

    def test_custom_nested_folder_and_case_insensitive_file_rules(self):
        self.put("src/keep.py", "included")
        self.put("src/[private]/hide.py", "MUST_NOT_EXPORT")
        self.put("other/DATA.CSV", "MUST_NOT_EXPORT")
        result = compile_tree(self.root, self.output, folder_rules=["src/[private]"], file_rules=["*.csv"])
        self.assertEqual(result.included, 1)
        self.assertNotIn("MUST_NOT_EXPORT", self.output.read_text(encoding="utf-8"))

    def test_known_token_and_placeholder(self):
        self.put("config.js", 'const key = "ghp_' + "A" * 36 + '";')
        self.put("example.py", 'api_key = "YOUR_API_KEY"')
        result = compile_tree(self.root, self.output)
        self.assertEqual(result.included, 1)
        self.assertEqual(result.skipped["possible credentials"], 1)

    @unittest.skipUnless(shutil.which("git"), "Git is not installed")
    def test_gitignore(self):
        initialized = subprocess.run(["git", "init", "--quiet", str(self.root)], capture_output=True, text=True)
        self.assertEqual(initialized.returncode, 0, initialized.stderr)
        self.put(".gitignore", "ignored/\nlocal.config\n")
        self.put("ignored/file.py", "HIDDEN_BY_GIT")
        self.put("local.config", "HIDDEN_BY_GIT")
        self.put("main.py", "print('included')")
        preview = preview_tree(self.root, self.output)
        self.assertEqual(preview.skipped["git ignored"], 2)
        self.assertEqual(next(entry for entry in preview.entries if entry.path == "ignored/file.py").reason, "git ignored")
        result = compile_tree(self.root, self.output)
        self.assertEqual(result.skipped["git ignored"], 2)
        self.assertNotIn("HIDDEN_BY_GIT", self.output.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
