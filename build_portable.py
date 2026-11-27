"""Build and verify the portable Windows release using the current interpreter."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

from app_info import APP_NAME, VERSION


ROOT = Path(__file__).resolve().parent


def run(arguments, **kwargs):
    subprocess.run(arguments, cwd=ROOT, check=True, **kwargs)


def package_release(executable: Path, verification: dict):
    if not verification.get("passed") or not verification.get("frozen"):
        raise ValueError("A passing packaged-app self-test is required before packaging.")
    readme = (ROOT / "packaging" / "PORTABLE-README.md").read_text(encoding="utf-8")
    (ROOT / "portable" / "README.md").write_text(f"Latest local build: **{executable.name}**\n\n" + readme, encoding="utf-8")
    digest = hashlib.sha256(executable.read_bytes()).hexdigest()
    (ROOT / "portable" / "SHA256SUMS.txt").write_text(f"{digest}  {executable.name}\n", encoding="utf-8")
    archive = ROOT / "Codebase-Compiler-Portable.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        # Never distribute personal preferences or previous exports in the ZIP.
        bundle.write(executable, "Codebase Compiler/Codebase Compiler.exe")
        bundle.writestr("Codebase Compiler/README.md", readme)
        bundle.writestr("Codebase Compiler/SHA256SUMS.txt", f"{digest}  Codebase Compiler.exe\n")
    print(f"\nVerified: {executable}\nShareable ZIP: {archive}\n" + "\n".join(verification["checks"]))


def main():
    if os.name != "nt":
        raise SystemExit("Build the Windows executable on Windows.")
    run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"])
    if not (ROOT / "assets" / "app.ico").is_file():
        run([sys.executable, "scripts/create_icon.py"])
    # Keep build caches inside the workspace rather than modifying global caches.
    env = os.environ.copy()
    env["PYINSTALLER_CONFIG_DIR"] = str(ROOT / "build" / "pyinstaller-cache")
    run([
        sys.executable, "-m", "PyInstaller", "--onefile", "--windowed", "--noupx",
        "--name", f"{APP_NAME} {VERSION}", "--icon", str(ROOT / "assets" / "app.ico"),
        "--add-data", str(ROOT / "assets" / "app.ico") + ":assets",
        "--add-data", str(ROOT / "assets" / "app.png") + ":assets",
        "--version-file", str(ROOT / "packaging" / "version_info.txt"), "--distpath", str(ROOT / "portable"),
        "--workpath", str(ROOT / "build" / "pyinstaller"), "--specpath", str(ROOT / "build"), "--noconfirm", str(ROOT / "compiler_ui.py"),
    ], env=env)
    executable = ROOT / "portable" / f"{APP_NAME} {VERSION}.exe"
    report = ROOT / "build" / "portable-self-test.json"
    # Verify using the bundled interpreter with Python and Git removed from PATH.
    isolated = os.environ.copy()
    windows = Path(os.environ.get("SystemRoot", r"C:\Windows"))
    isolated["PATH"] = str(windows / "System32") + os.pathsep + str(windows)
    for name in ("PYTHONHOME", "PYTHONPATH", "TCL_LIBRARY", "TK_LIBRARY"):
        isolated.pop(name, None)
    report.unlink(missing_ok=True)
    result = subprocess.run([str(executable), "--self-test", str(report)], cwd=ROOT / "portable", env=isolated, timeout=120)
    if not report.is_file():
        raise SystemExit(f"Packaged app did not produce a self-test report (exit {result.returncode}).")
    verification = json.loads(report.read_text(encoding="utf-8"))
    if result.returncode != 0 or not verification.get("passed") or not verification.get("frozen"):
        raise SystemExit(json.dumps(verification, indent=2, ensure_ascii=False))
    verification["executable_sha256"] = hashlib.sha256(executable.read_bytes()).hexdigest()
    verification["version"] = VERSION
    report.write_text(json.dumps(verification, indent=2), encoding="utf-8")
    package_release(executable, verification)


if __name__ == "__main__":
    main()
