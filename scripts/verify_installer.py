"""Exercise the real setup engine using isolated app, shortcut, and data paths."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import winreg

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app_info import APP_NAME, VERSION
from app_settings import SettingsStore, SETTINGS_FILENAME, clean_preferences
from build_installer import compiler_path, compile_setup

TEST_UNINSTALL = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\{D61B928B-4A30-48DE-8E21-2F34AC22BA73}_is1"


def run(arguments, **kwargs):
    subprocess.run([str(value) for value in arguments], check=True, timeout=120, **kwargs)


def main():
    build = (ROOT / "build").resolve()
    base = Path(tempfile.mkdtemp(prefix="installer-verify-", dir=build)).resolve()
    assert base.is_relative_to(build) and base != build
    app = base / "app"
    executable = app / "Codebase Compiler.exe"
    settings = base / "local" / "Codebase Compiler" / "User Data" / SETTINGS_FILENAME
    payload = ROOT / "portable" / f"{APP_NAME} {VERSION}.exe"
    compiler = compiler_path()
    checks = []
    installed = False
    report = {"passed": False, "root": str(base), "checks": checks}
    try:
        first = compile_setup(compiler, payload, base / "v1", test_root=base)
        major_minor, patch = VERSION.rsplit(".", 1)
        upgraded_version = major_minor + "." + str(int(patch) + 1)
        second = compile_setup(compiler, payload, base / "v2", version=upgraded_version, test_root=base)
        run([first, "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/SP-", "/TASKS=desktopicon", f"/LOG={base / 'install.log'}"])
        installed = True
        assert executable.is_file() and (app / "codebase-compiler.install").is_file()
        assert not settings.exists(), "Setup must not seed personal settings"
        checks.append("Per-user setup installed the executable, edition marker, and uninstaller without seeding settings")
        links = [base / "Start Menu" / "Codebase Compiler.lnk", base / "Start Menu" / "Uninstall Codebase Compiler.lnk", base / "Desktop" / "Codebase Compiler.lnk"]
        assert all(path.is_file() for path in links), "Missing shortcuts"
        # Read .lnk metadata through the native Windows shortcut API.
        ps = "$taskShell = New-Object -ComObject WScript.Shell; $taskLinks = $env:COMPILER_TEST_LINKS | ConvertFrom-Json; @($taskLinks | ForEach-Object { $taskShell.CreateShortcut($_).TargetPath }) | ConvertTo-Json -Compress"
        env = os.environ.copy()
        env["COMPILER_TEST_LINKS"] = json.dumps([str(path) for path in links])
        targets = json.loads(subprocess.check_output(["powershell", "-NoProfile", "-Command", ps], env=env, text=True))
        assert Path(targets[0]) == executable and Path(targets[2]) == executable
        assert Path(targets[1]) == app / "unins000.exe"
        checks.append("Start menu app/uninstaller and desktop shortcuts point to the installed programs")
        fixture = clean_preferences({"source": str(base / "Sample project"), "folder_rules": {"private": True, "build": False}, "file_rules": {"*.csv": True}, "app": {"theme": "Dark", "text_size": 115, "reopen_last_project": False, "remember_window": False}})
        assert SettingsStore(settings).save(fixture)
        original = settings.read_bytes()
        env["LOCALAPPDATA"] = str(base / "local")
        def read_preferences(name):
            destination = base / name
            run([executable, "--settings-check", destination], env=env)
            data = json.loads(destination.read_text(encoding="utf-8"))
            assert data["installed"] and Path(data["path"]) == settings
            assert not data["error"] and data["preferences"] == fixture
        read_preferences("before-update.json")
        (app / "README.md").write_text("Old version payload", encoding="utf-8")
        run([second, "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/SP-", f"/LOG={base / 'upgrade.log'}"])
        assert settings.read_bytes() == original, "Upgrade modified preferences"
        assert "Windows installed edition" in (app / "README.md").read_text(encoding="utf-8")
        assert all(path.is_file() for path in links)
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, TEST_UNINSTALL) as key:
            assert winreg.QueryValueEx(key, "DisplayVersion")[0] == upgraded_version
        read_preferences("after-update.json")
        checks.append("Version upgrade replaced app files, reused shortcut choices, and preserved exact settings bytes and all profiles")
        gui_report = base / "installed-self-test.json"
        run([executable, "--self-test", gui_report], env=env)
        assert json.loads(gui_report.read_text(encoding="utf-8"))["passed"]
        assert settings.read_bytes() == original
        checks.append("Installed bundled runtime passed GUI, theme, profiles, preview, and 502-file export tests")
        run([app / "unins000.exe", "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", f"/LOG={base / 'uninstall.log'}"])
        installed = False
        deadline = time.monotonic() + 30
        while executable.exists() and time.monotonic() < deadline:
            time.sleep(0.25)
        assert not executable.exists() and not (app / "codebase-compiler.install").exists()
        assert not any(path.exists() for path in links)
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, TEST_UNINSTALL):
                raise AssertionError("Uninstall registration remains")
        except FileNotFoundError:
            pass
        assert settings.read_bytes() == original
        checks.append("Uninstaller removed app, shortcuts, and Windows registration while retaining settings")
        report.update(passed=True, settings_sha256=hashlib.sha256(original).hexdigest())
    finally:
        if installed and (app / "unins000.exe").exists():
            run([app / "unins000.exe", "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"])
        (build / "installer-verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
