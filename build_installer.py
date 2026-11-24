"""Build a per-user installer from the verified portable release on Windows."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

from app_info import APP_NAME, VERSION

ROOT = Path(__file__).resolve().parent


def compiler_path(value=None):
    candidates = [value, os.environ.get("ISCC"), shutil.which("ISCC"),
                  ROOT / "build" / "tools" / "InnoSetup7" / "ISCC.exe"]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return Path(candidate).resolve()
    raise SystemExit("Install Inno Setup 7, then pass --compiler PATH_TO_ISCC.exe or set ISCC.")


def compile_setup(compiler, payload, output, version=VERSION, test_root=None):
    output.mkdir(parents=True, exist_ok=True)
    arguments = [str(compiler), "/Qp", f"/DAppVersion={version}", f"/DPayload={payload}", f"/DOutputPath={output}"]
    if test_root:
        arguments.append(f"/DInstallerTestRoot={test_root}")
    for attempt in range(3):
        result = subprocess.run([*arguments, str(ROOT / "packaging" / "installer.iss")], cwd=ROOT, capture_output=True, text=True)
        if result.returncode == 0:
            break
        output_text = result.stdout + result.stderr
        # Executable scanning can briefly lock PE resources during creation.
        # Retry only this known transient error; never change security settings.
        if "EndUpdateResource failed" in output_text and attempt < 2:
            time.sleep(2 * (attempt + 1))
            continue
        raise RuntimeError(output_text)
    return output / f"Codebase-Compiler-Setup-{version}.exe"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path)
    parser.add_argument("--skip-portable-build", action="store_true", help="Use an already verified current portable build")
    args = parser.parse_args()
    if os.name != "nt":
        raise SystemExit("Build the Windows installer on Windows.")
    compiler = compiler_path(args.compiler)
    if not args.skip_portable_build:
        subprocess.run([sys.executable, str(ROOT / "build_portable.py")], cwd=ROOT, check=True)
    payload = ROOT / "portable" / f"{APP_NAME} {VERSION}.exe"
    if not payload.is_file():
        raise SystemExit("Build the current portable executable first.")
    report = ROOT / "build" / "portable-self-test.json"
    verification = json.loads(report.read_text(encoding="utf-8"))
    if not verification.get("passed") or not verification.get("frozen"):
        raise SystemExit("A passing packaged-app self-test is required.")
    if verification.get("version") != VERSION or verification.get("executable_sha256") != hashlib.sha256(payload.read_bytes()).hexdigest():
        raise SystemExit("The packaged-app self-test does not match this executable. Rebuild the portable release.")
    output = ROOT / "installer"
    setup = compile_setup(compiler, payload, output)
    digest = hashlib.sha256(setup.read_bytes()).hexdigest()
    (output / "SHA256SUMS.txt").write_text(f"{digest}  {setup.name}\n", encoding="utf-8")
    shutil.copyfile(ROOT / "packaging" / "INSTALLED-README.md", output / "README.md")
    print(f"Installer: {setup}\nSHA256: {digest}")


if __name__ == "__main__":
    main()
