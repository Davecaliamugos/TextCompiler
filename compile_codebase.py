"""Combine a source tree into a readable text file. Requires Python 3.10+."""

from __future__ import annotations

import argparse
from collections import Counter
from contextlib import nullcontext
from dataclasses import dataclass
from fnmatch import fnmatchcase
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from typing import Callable


SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "bower_components", "vendor",
    "packages", ".venv", "venv", "env", ".env", "site-packages",
    "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
    ".next", ".nuxt", ".svelte-kit", ".angular", ".cache", "coverage",
    "dist", "build", "target", "bin", "obj", ".idea", ".vscode",
    ".aws", ".ssh", ".azure", ".kube", ".terraform", "secrets",
}
SKIP_NAMES = {
    "package.json", "package-lock.json", "npm-shrinkwrap.json", "yarn.lock",
    "pnpm-lock.yaml", "bun.lock", "bun.lockb", "composer.lock", "poetry.lock",
    "pipfile.lock", "uv.lock", "cargo.lock", "gemfile.lock", "packages.lock.json",
    ".npmrc", ".pypirc", ".netrc", "credentials", "credentials.json",
    "secrets.json", "secrets.yaml", "secrets.yml", "id_rsa", "id_dsa",
    "id_ecdsa", "id_ed25519", ".ds_store", "thumbs.db",
}
SKIP_SUFFIXES = {
    ".txt", ".sql", ".env", ".pem", ".key", ".p12", ".pfx", ".jks", ".keystore",
    ".crt", ".cer", ".pub", ".log", ".map", ".pyc", ".pyo",
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".pdf",
    ".zip", ".gz", ".tar", ".7z", ".rar", ".exe", ".dll", ".so",
    ".dylib", ".class", ".jar", ".wasm", ".db", ".sqlite", ".sqlite3",
    ".mp3", ".mp4", ".wav", ".mov", ".woff", ".woff2", ".ttf",
}
PROTECTED_DIRS = {".git", ".hg", ".svn", ".env", ".aws", ".ssh", ".azure", ".kube", ".terraform", "secrets"}
PROTECTED_SUFFIXES = {".env", ".pem", ".key", ".p12", ".pfx", ".jks", ".keystore", ".crt", ".cer", ".pub"}
PROTECTED_NAMES = {".npmrc", ".pypirc", ".netrc", "credentials", "id_rsa", "id_dsa", "id_ecdsa", "id_ed25519", "codebase-compiler.settings.json"}
DEFAULT_FOLDER_RULES = sorted(SKIP_DIRS - PROTECTED_DIRS)
DEFAULT_FILE_RULES = sorted(
    (SKIP_NAMES - PROTECTED_NAMES - {name for name in SKIP_NAMES if "secret" in name or "credential" in name})
    | {"*" + suffix for suffix in SKIP_SUFFIXES - PROTECTED_SUFFIXES}
    | {"*.min.js", "*.min.css"}
)
SECRET_PATTERNS = [
    re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----"),
    re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{30,}\b"),
    re.compile(r"\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{20,}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{20,}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),
    re.compile(r"\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis)://[^\s:/]+:[^\s@]+@", re.I),
]
ASSIGNMENT = re.compile(
    r'''["']?\b(?:password|passwd|api[_-]?key|access[_-]?token|auth[_-]?token|client[_-]?secret|secret[_-]?key|private[_-]?key)\b["']?\s*[:=]\s*["']([^"'\r\n]+)["']''',
    re.I,
)


@dataclass
class Result:
    output: Path
    included: int
    skipped: Counter
    warnings: list[str]
    estimated_bytes: int = 0


@dataclass(frozen=True)
class PreviewEntry:
    path: str
    included: bool
    reason: str
    kind: str = "file"
    size: int | None = None


@dataclass
class PreviewResult:
    entries: list[PreviewEntry]
    included: int
    skipped: Counter
    estimated_bytes: int
    warnings: list[str]


def contains_secret(content: str) -> bool:
    if any(pattern.search(content) for pattern in SECRET_PATTERNS):
        return True
    for match in ASSIGNMENT.finditer(content):
        value = match.group(1).strip()
        # Placeholders and variable interpolation are common in example code.
        placeholder = (
            len(value) < 4 or value.lower() in {
                "password", "secret", "token", "changeme", "change-me", "example",
                "placeholder", "test", "testing", "dummy", "redacted", "none", "null",
            }
            or any(mark in value.lower() for mark in ("your_", "your-", "example", "placeholder"))
            or value.startswith(("$", "{{", "<", "%"))
        )
        if not placeholder:
            return True
    return False


def matches_exclusion(relative: str, patterns: list[str]) -> bool:
    parts = relative.split("/")
    for pattern in patterns:
        pattern = pattern.replace("\\", "/").strip().strip("/")
        if not pattern:
            continue
        if relative == pattern:
            return True
        if fnmatchcase(relative, pattern):
            return True
        if "/" not in pattern and any(fnmatchcase(part, pattern) for part in parts):
            return True
        if relative.startswith(pattern + "/"):
            return True
    return False


def filename_protected(path: Path) -> bool:
    name = path.name.lower()
    return (
        name in PROTECTED_NAMES or path.suffix.lower() in PROTECTED_SUFFIXES
        or name.startswith(".env") or name.endswith(".env")
        or any(word in name for word in ("credential", "secret", "service-account", "service_account"))
        or name.startswith(("appsettings.", "terraform.tfstate"))
        or name.startswith(".codebase-compiler.settings.")
        or name.endswith(".tfvars")
    )


def filename_excluded(path: Path, file_rules: list[str] | None = None) -> bool:
    return filename_protected(path) or matches_exclusion(path.name.lower(), DEFAULT_FILE_RULES if file_rules is None else file_rules)


def git_ignored(root: Path, paths: list[str], warnings: list[str]) -> set[str]:
    """Ask Git to evaluate its ignore rules, when the source belongs to a repo."""
    try:
        hidden_process = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
        probe = subprocess.run(
            ["git", "-c", "core.fsmonitor=false", "-C", str(root), "rev-parse", "--show-toplevel"],
            capture_output=True, timeout=10, **hidden_process,
        )
        if probe.returncode:
            if (root / ".gitignore").exists():
                warnings.append("Git ignore rules were not applied: this folder is not a usable Git repository. Use --exclude for extra exclusions.")
            return set()
        if not paths:
            return set()
        result = subprocess.run(
            ["git", "-c", "core.fsmonitor=false", "-C", str(root), "check-ignore", "--no-index", "-z", "--stdin"],
            input=("\0".join(paths) + "\0").encode("utf-8"), capture_output=True, timeout=30, **hidden_process,
        )
        if result.returncode not in (0, 1):
            warnings.append("Git ignore rules could not be read. Use --exclude for extra exclusions.")
            return set()
        return set(result.stdout.decode("utf-8", errors="replace").strip("\0").split("\0"))
    except (OSError, subprocess.TimeoutExpired):
        warnings.append("Git is unavailable or timed out; Git ignore rules were not applied.")
        return set()


def _process_tree(
    source: Path, output: Path, *, exclude: list[str] | None = None,
    max_file_bytes: int = 1024 * 1024, max_total_bytes: int = 50 * 1024 * 1024,
    folder_rules: list[str] | None = None, file_rules: list[str] | None = None,
    respect_gitignore: bool = True, progress: Callable[[str], None] | None = None,
    write_output: bool = True, on_entry: Callable[[PreviewEntry], None] | None = None,
) -> Result:
    source = source.resolve()
    output = output.absolute()
    if not source.is_dir():
        raise ValueError(f"Source folder does not exist: {source}")
    if max_file_bytes <= 0 or max_total_bytes <= 0:
        raise ValueError("Size limits must be greater than zero.")
    if output.suffix.lower() != ".txt":
        raise ValueError("Output must have a .txt extension.")
    if write_output and output.exists():
        raise ValueError(f"Output already exists; choose another --output path: {output}")
    patterns = exclude or []
    folders = [rule.lower() for rule in (DEFAULT_FOLDER_RULES if folder_rules is None else folder_rules)]
    file_patterns = [rule.lower() for rule in (DEFAULT_FILE_RULES if file_rules is None else file_rules)]
    skipped: Counter = Counter()
    warnings: list[str] = []
    candidates: list[Path] = []
    if progress:
        progress("Scanning folders...")

    def record(path, reason, *, kind="file", size=None, detail=None):
        skipped[reason] += 1
        if on_entry:
            try:
                relative = Path(path).relative_to(source).as_posix()
            except ValueError:
                relative = "."
            on_entry(PreviewEntry(relative, False, detail or reason, kind, size))

    def walk_error(error: OSError) -> None:
        record(error.filename or source, "unreadable directory", kind="folder")

    for directory, dirs, files in os.walk(source, followlinks=False, onerror=walk_error):
        parent = Path(directory)
        kept_dirs = []
        for name in sorted(dirs):
            child = parent / name
            relative = child.relative_to(source).as_posix()
            if name.lower() in PROTECTED_DIRS or matches_exclusion(relative.lower(), folders) or matches_exclusion(relative, patterns):
                detail = "Protected folder; contents not scanned" if name.lower() in PROTECTED_DIRS else "Folder exclusion rule; contents not scanned"
                record(child, "excluded directory", kind="folder", detail=detail)
            else:
                try:
                    # Windows junctions also carry the reparse-point attribute.
                    linked = child.is_symlink() or bool(getattr(child.lstat(), "st_file_attributes", 0) & 0x400)
                except OSError:
                    record(child, "unreadable directory", kind="folder")
                    continue
                if linked:
                    record(child, "linked directory", kind="folder")
                else:
                    kept_dirs.append(name)
        dirs[:] = kept_dirs
        for name in sorted(files):
            path = parent / name
            relative = path.relative_to(source).as_posix()
            try:
                linked = path.is_symlink() or bool(getattr(path.lstat(), "st_file_attributes", 0) & 0x400)
            except OSError:
                record(path, "unreadable file")
                continue
            if linked:
                record(path, "linked file")
            elif path.absolute() == output or filename_excluded(path, file_patterns) or matches_exclusion(relative.lower(), file_patterns) or matches_exclusion(relative, patterns):
                detail = "Protected environment / credential file" if filename_protected(path) else "File exclusion rule"
                if path.absolute() == output:
                    detail = "Export destination"
                record(path, "excluded file", detail=detail)
            else:
                candidates.append(path)

    if progress:
        progress(f"Checking ignore rules for {len(candidates):,} candidate files...")
    ignored = git_ignored(source, [p.relative_to(source).as_posix() for p in candidates], warnings) if respect_gitignore else set()
    if write_output:
        output.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    included = total = 0
    try:
        context = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=output.parent, delete=False) if write_output else nullcontext(None)
        header = "CODEBASE EXPORT\nPaths are relative to the source folder.\n\n"
        with context as handle:
            if handle is not None:
                temporary = Path(handle.name)
                handle.write(header)
            for index, path in enumerate(sorted(candidates), 1):
                if progress and (index == 1 or index % 25 == 0 or index == len(candidates)):
                    progress(f"Reading file {index:,} of {len(candidates):,}...")
                relative = path.relative_to(source).as_posix()
                if relative in ignored:
                    record(path, "git ignored")
                    continue
                try:
                    size = path.stat().st_size
                    if size > max_file_bytes:
                        record(path, "file size limit", size=size)
                        continue
                    with path.open("rb") as source_file:
                        data = source_file.read(max_file_bytes + 1)
                    if len(data) > max_file_bytes:
                        record(path, "file size limit", size=len(data))
                        continue
                    if b"\0" in data:
                        record(path, "binary file", size=len(data))
                        continue
                    content = data.decode("utf-8-sig")
                    if any(ord(c) < 32 and c not in "\n\r\t\f" for c in content):
                        record(path, "binary file", size=len(data))
                        continue
                except UnicodeDecodeError:
                    record(path, "non-UTF-8 file")
                    continue
                except OSError:
                    record(path, "unreadable file")
                    continue
                if contains_secret(content):
                    record(path, "possible credentials")
                    continue
                block = f"{'=' * 80}\nFILE: {relative}\n{'=' * 80}\n{content}\n\n"
                block_bytes = len(block.encode("utf-8"))
                if total + block_bytes > max_total_bytes:
                    record(path, "total size limit", size=len(data))
                    continue
                if handle is not None:
                    handle.write(block)
                total += block_bytes
                included += 1
                if on_entry:
                    on_entry(PreviewEntry(relative, True, "Included", size=len(data)))
            footer = f"END OF EXPORT — {included} files included.\n"
            if handle is not None:
                handle.write(footer)
        # Exclusive creation protects existing exports, including concurrent runs.
        if write_output:
            with output.open("xb") as destination:
                try:
                    with temporary.open("rb") as incoming:
                        shutil.copyfileobj(incoming, destination)
                except OSError:
                    destination.close()
                    output.unlink(missing_ok=True)
                    raise
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return Result(output, included, skipped, warnings, len(header.encode("utf-8")) + total + len(footer.encode("utf-8")))


def compile_tree(source: Path, output: Path, **options) -> Result:
    """Export source files, rechecking every file and exclusion at export time."""
    return _process_tree(source, output, **options)


def preview_tree(source: Path, output: Path | None = None, **options) -> PreviewResult:
    """Read-only scan; returns paths and decisions, never source or secret contents."""
    entries: list[PreviewEntry] = []
    result = _process_tree(source, output or source / "codebase.txt", write_output=False, on_entry=entries.append, **options)
    entries.sort(key=lambda entry: entry.path.lower())
    return PreviewResult(entries, result.included, result.skipped, result.estimated_bytes, result.warnings)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?", type=Path, default=Path.cwd(), help="source folder (default: current folder)")
    parser.add_argument("-o", "--output", type=Path, default=Path("codebase.txt"), help="new output .txt path (default: codebase.txt)")
    parser.add_argument("--exclude", action="append", default=[], help="extra path or glob to exclude; repeat as needed")
    parser.add_argument("--max-file-mb", type=float, default=1, help="maximum size per source file (default: 1 MiB)")
    parser.add_argument("--max-total-mb", type=float, default=50, help="maximum combined source blocks (default: 50 MiB)")
    args = parser.parse_args()
    try:
        if not (0 < args.max_file_mb < float("inf") and 0 < args.max_total_mb < float("inf")):
            raise ValueError("Size limits must be finite and greater than zero.")
        result = compile_tree(args.source, args.output, exclude=args.exclude,
                              max_file_bytes=int(args.max_file_mb * 1024 * 1024),
                              max_total_bytes=int(args.max_total_mb * 1024 * 1024))
    except (ValueError, OSError) as error:
        parser.exit(1, f"Error: {error}\n")
    print(f"Created {result.output}\nIncluded {result.included} files.")
    for reason, count in sorted(result.skipped.items()):
        print(f"Skipped {count}: {reason}")
    for warning in result.warnings:
        print(f"Warning: {warning}")
    print("Review the export before sharing: automatic secret detection cannot catch every sensitive value.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
