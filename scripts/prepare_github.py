"""Stage reviewed source and existing verified binaries for manual GitHub upload."""

import hashlib
import json
from pathlib import Path
import shutil
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app_info import APP_NAME, VERSION


# Deliberately explicit: never archive a whole working directory or private data.
SOURCE_FILES = (
    ".gitignore", ".gitattributes", "README.md", "CHANGELOG.md", "requirements-build.txt",
    "Launch Compiler.vbs", "app_info.py", "app_settings.py", "appearance.py",
    "build_installer.py", "build_portable.py", "compile_codebase.py", "compiler_ui.py",
    "portable_check.py", "preview_controller.py", "preview_panel.py", "project_picker.py",
    "project_profiles.py", "scrollable_page.py", "settings_controller.py", "settings_page.py",
    "ui_components.py", "ui_layout.py", "window_state.py",
    "assets/app.ico", "assets/app.png", "assets/app.svg",
    "docs/USER-GUIDE.md", "docs/DEVELOPMENT.md", "docs/PUBLISHING.md",
    "docs/assets/download-installer.svg", "docs/assets/download-portable.svg",
    "packaging/installer.iss", "packaging/version_info.txt", "packaging/codebase-compiler.install",
    "packaging/INSTALLER-NOTES.txt", "packaging/INSTALLED-README.md",
    "packaging/PORTABLE-README.md", "packaging/GITHUB-RELEASE-NOTES.md",
    "scripts/create_icon.py", "scripts/verify_installer.py", "scripts/prepare_github.py",
)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    payload = ROOT / "portable" / f"{APP_NAME} {VERSION}.exe"
    setup = ROOT / "installer" / f"Codebase-Compiler-Setup-{VERSION}.exe"
    portable = ROOT / "Codebase-Compiler-Portable.zip"
    verification = json.loads((ROOT / "build" / "portable-self-test.json").read_text(encoding="utf-8"))
    if not verification.get("passed") or not verification.get("frozen") or verification.get("version") != VERSION or verification.get("executable_sha256") != sha256(payload):
        raise SystemExit("Rebuild and verify the current portable executable before staging.")
    expected_setup = (ROOT / "installer" / "SHA256SUMS.txt").read_text(encoding="utf-8").strip()
    if expected_setup != f"{sha256(setup)}  {setup.name}":
        raise SystemExit("Installer checksum does not match. Rebuild it before staging.")
    with zipfile.ZipFile(portable) as bundle:
        expected_files = {"Codebase Compiler/Codebase Compiler.exe", "Codebase Compiler/README.md", "Codebase Compiler/SHA256SUMS.txt"}
        if set(bundle.namelist()) != expected_files or len(bundle.namelist()) != len(expected_files):
            raise SystemExit("Portable archive contains unexpected files.")
        if hashlib.sha256(bundle.read("Codebase Compiler/Codebase Compiler.exe")).hexdigest() != sha256(payload):
            raise SystemExit("Portable archive does not match the verified executable.")
        if bundle.read("Codebase Compiler/SHA256SUMS.txt").decode("utf-8").strip() != f"{sha256(payload)}  Codebase Compiler.exe":
            raise SystemExit("Portable archive checksum is invalid.")
    sources = [ROOT / name for name in SOURCE_FILES]
    sources.extend(sorted((ROOT / "tests").glob("test_*.py")))
    for source in sources:
        if not source.is_file() or source.is_symlink() or not source.resolve().is_relative_to(ROOT):
            raise SystemExit(f"Missing or unexpected public source file: {source}")
    output = ROOT / "github"
    release = output / "release-assets"
    release.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(setup, release / "Codebase-Compiler-Setup.exe")
    shutil.copyfile(portable, release / "Codebase-Compiler-Portable.zip")
    checksums = "".join(f"{sha256(release / name)}  {name}\n" for name in ("Codebase-Compiler-Setup.exe", "Codebase-Compiler-Portable.zip"))
    (release / "SHA256SUMS.txt").write_text(checksums, encoding="utf-8")
    shutil.copyfile(ROOT / "packaging" / "GITHUB-RELEASE-NOTES.md", output / "RELEASE-NOTES.md")
    archive = output / "Codebase-Compiler-Source.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        for source in sources:
            bundle.write(source, source.relative_to(ROOT).as_posix())
    (output / "UPLOAD-GUIDE.md").write_text(
        "# GitHub upload package\n\n"
        "Repository: https://github.com/Davecaliamugos/Compiler\n\n"
        "1. Extract Codebase-Compiler-Source.zip and add its files to the repository root.\n"
        f"2. Create release v{VERSION} on that source commit.\n"
        "3. Paste RELEASE-NOTES.md into the release description.\n"
        "4. Attach the three files inside release-assets and publish as latest.\n\n"
        "The README download buttons work after those assets are published.\n"
        "Detailed instructions are in docs/PUBLISHING.md inside the source archive.\n",
        encoding="utf-8",
    )
    print(f"Source archive: {archive}\nPublic source files: {len(sources)}\nRelease assets: {release}\nNo GitHub changes have been published.")


if __name__ == "__main__":
    main()
