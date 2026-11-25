"""Stage documentation and compiled downloads only; never export app source."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app_info import APP_NAME, VERSION

PUBLIC_REPOSITORY = "https://github.com/Davecaliamugos/Compiler-Downloads"
PUBLIC_FILES = {
    ".gitignore", "README.md", "USER-GUIDE.md", "CHANGELOG.md",
    "assets/app.png", "assets/download-installer.svg", "assets/download-portable.svg",
}
PUBLIC_IGNORE = """# Only reviewed public documentation and images may be tracked.
*
!/.gitignore
!/README.md
!/USER-GUIDE.md
!/CHANGELOG.md
!/assets/
!/assets/app.png
!/assets/download-installer.svg
!/assets/download-portable.svg
"""


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_public_tree(directory):
    files = {path.relative_to(directory).as_posix() for path in directory.rglob("*")
             if path.is_file() and ".git" not in path.relative_to(directory).parts}
    if files != PUBLIC_FILES:
        raise ValueError(f"Public file list differs from the approved list: {sorted(files ^ PUBLIC_FILES)}")
    for name in PUBLIC_FILES:
        path = directory / name
        if path.is_symlink() or not path.resolve().is_relative_to(directory.resolve()):
            raise ValueError("Public files must not be links or escape the staging folder.")


def release_inputs(release_dir):
    if release_dir is None and (ROOT / "installer" / f"Codebase-Compiler-Setup-{VERSION}.exe").is_file():
        setup = ROOT / "installer" / f"Codebase-Compiler-Setup-{VERSION}.exe"
        portable = ROOT / "Codebase-Compiler-Portable.zip"
        payload = ROOT / "portable" / f"{APP_NAME} {VERSION}.exe"
        report = json.loads((ROOT / "build" / "portable-self-test.json").read_text(encoding="utf-8"))
        if not report.get("passed") or not report.get("frozen") or report.get("version") != VERSION or report.get("executable_sha256") != sha256(payload):
            raise ValueError("Rebuild and verify the current portable executable before staging.")
        expected = (ROOT / "installer" / "SHA256SUMS.txt").read_text(encoding="utf-8").strip()
        if expected != f"{sha256(setup)}  {setup.name}":
            raise ValueError("Installer checksum mismatch.")
    else:
        release_dir = release_dir or ROOT.parent / "Compiler Releases" / VERSION
        assets = release_dir / "release-assets" if (release_dir / "release-assets").is_dir() else release_dir
        setup = assets / "Codebase-Compiler-Setup.exe"
        portable = assets / "Codebase-Compiler-Portable.zip"
        checksums = dict(line.split("  ", 1)[::-1] for line in (assets / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines())
        for path in (setup, portable):
            if checksums.get(path.name) != sha256(path):
                raise ValueError(f"Existing release checksum mismatch: {path.name}")
    with zipfile.ZipFile(portable) as bundle:
        expected_files = {"Codebase Compiler/Codebase Compiler.exe", "Codebase Compiler/README.md", "Codebase Compiler/SHA256SUMS.txt"}
        if set(bundle.namelist()) != expected_files or len(bundle.namelist()) != 3 or bundle.testzip():
            raise ValueError("Portable ZIP must contain only the executable, readme, and checksum.")
        digest = hashlib.sha256(bundle.read("Codebase Compiler/Codebase Compiler.exe")).hexdigest()
        if bundle.read("Codebase Compiler/SHA256SUMS.txt").decode("utf-8").strip() != f"{digest}  Codebase Compiler.exe":
            raise ValueError("Portable executable checksum mismatch.")
        if f"Version {VERSION}" not in bundle.read("Codebase Compiler/README.md").decode("utf-8"):
            raise ValueError("Portable archive version does not match this release.")
    return setup, portable


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release-dir", type=Path, help="Existing release folder with app downloads and checksums")
    args = parser.parse_args()
    setup, portable = release_inputs(args.release_dir)
    output = ROOT / "github"
    if (output / "Codebase-Compiler-Source.zip").exists():
        raise SystemExit("Move the legacy source archive into private storage before staging public downloads.")
    repository = output / "repository"
    (repository / "assets").mkdir(parents=True, exist_ok=True)
    (repository / ".gitignore").write_text(PUBLIC_IGNORE, encoding="utf-8")
    shutil.copyfile(ROOT / "packaging" / "DOWNLOADS-README.md", repository / "README.md")
    guide = (ROOT / "docs" / "USER-GUIDE.md").read_text(encoding="utf-8")
    guide = guide.replace("../README.md", "README.md")
    guide = guide.replace("https://github.com/Davecaliamugos/Compiler/", PUBLIC_REPOSITORY + "/")
    guide = re.sub(r"^\| Source \|.*\n", "", guide, flags=re.MULTILINE)
    guide = guide.replace("GitHub's **Download ZIP** downloads source code.", "GitHub's **Download ZIP** downloads this repository's documentation.")
    guide = guide.replace("Python files downloaded instead of the app", "Documentation downloaded instead of the app")
    (repository / "USER-GUIDE.md").write_text(guide, encoding="utf-8")
    shutil.copyfile(ROOT / "CHANGELOG.md", repository / "CHANGELOG.md")
    shutil.copyfile(ROOT / "assets" / "app.png", repository / "assets" / "app.png")
    for name in ("download-installer.svg", "download-portable.svg"):
        shutil.copyfile(ROOT / "docs" / "assets" / name, repository / "assets" / name)
    verify_public_tree(repository)
    archive = output / "Codebase-Compiler-Downloads.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        for name in sorted(PUBLIC_FILES):
            bundle.write(repository / name, name)
    release = output / "release-assets"
    release.mkdir(exist_ok=True)
    for source, name in ((setup, "Codebase-Compiler-Setup.exe"), (portable, "Codebase-Compiler-Portable.zip")):
        shutil.copyfile(source, release / name)
    (release / "SHA256SUMS.txt").write_text("".join(f"{sha256(release / name)}  {name}\n" for name in ("Codebase-Compiler-Setup.exe", "Codebase-Compiler-Portable.zip")), encoding="utf-8")
    shutil.copyfile(ROOT / "packaging" / "GITHUB-RELEASE-NOTES.md", output / "RELEASE-NOTES.md")
    (output / "UPLOAD-GUIDE.md").write_text(
        f"# Downloads-only repository\n\nPublic repository: {PUBLIC_REPOSITORY}\n\n"
        "Upload only the seven files in repository/, or extract Codebase-Compiler-Downloads.zip.\n"
        "Never upload the private app source folder, its Git history, or a source archive.\n"
        f"Create release v{VERSION} on the documentation commit, paste RELEASE-NOTES.md, and attach\n"
        "only the three files from release-assets/. Keep the app source repository private.\n",
        encoding="utf-8",
    )
    print(f"Public documentation: {repository}\nApproved public files: {len(PUBLIC_FILES)}\nDocumentation ZIP: {archive}\nRelease assets: {release}\nNo application source has been copied or published.")


if __name__ == "__main__":
    main()
