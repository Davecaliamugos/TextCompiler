"""Bounded, read-only content loading for files approved by the preview scan."""

from dataclasses import dataclass
import os
from pathlib import Path, PurePosixPath
import stat

from compile_codebase import DEFAULT_FOLDER_RULES, PROTECTED_DIRS, PreviewEntry, contains_secret, filename_excluded, filename_protected, git_ignored, matches_exclusion

MAX_READ_BYTES = 2 * 1024 * 1024
MAX_DISPLAY_BYTES = 128 * 1024
MAX_DISPLAY_LINES = 4000


class PreviewUnavailable(ValueError):
    pass


@dataclass(frozen=True)
class FileContent:
    path: str
    text: str
    total_bytes: int
    total_lines: int
    truncated: bool
    newline: str = "LF"


def read_preview_content(source: Path, entry: PreviewEntry, *, max_file_bytes=1024 * 1024,
                         folder_rules=None, file_rules=None, respect_gitignore=True, **_options):
    if not entry.included or entry.kind != "file":
        raise PreviewUnavailable("Skipped files and folders are not opened in the content viewer.")
    relative = PurePosixPath(entry.path)
    if relative.is_absolute() or not relative.parts or any(part in ("..", ".") for part in relative.parts) or "\\" in entry.path or "\0" in entry.path:
        raise PreviewUnavailable("The selected path is outside the project.")
    root = Path(source).resolve(strict=True)
    path = root.joinpath(*relative.parts)
    if filename_protected(path) or filename_excluded(path, file_rules):
        raise PreviewUnavailable("This file is protected or excluded. Its contents remain hidden.")
    if any(part.lower() in PROTECTED_DIRS for part in relative.parts[:-1]):
        raise PreviewUnavailable("Files inside protected folders remain hidden.")
    folders = DEFAULT_FOLDER_RULES if folder_rules is None else folder_rules
    if matches_exclusion(relative.parent.as_posix().lower(), [rule.lower() for rule in folders]):
        raise PreviewUnavailable("The folder is now excluded. Refresh the file list.")
    if file_rules is not None and matches_exclusion(entry.path.lower(), [rule.lower() for rule in file_rules]):
        raise PreviewUnavailable("This file is now excluded. Refresh the file list.")

    def checked_path():
        candidate = root
        for part in relative.parts:
            candidate = candidate / part
            information = candidate.lstat()
            if stat.S_ISLNK(information.st_mode) or getattr(information, "st_file_attributes", 0) & 0x400:
                raise PreviewUnavailable("Linked files and linked folders are not opened.")
        if not candidate.resolve(strict=True).is_relative_to(root):
            raise PreviewUnavailable("The selected path is outside the project.")
        information = candidate.lstat()
        if not stat.S_ISREG(information.st_mode):
            raise PreviewUnavailable("Select a regular source file to preview.")
        return information

    before = checked_path()
    if before.st_size > max_file_bytes:
        raise PreviewUnavailable("This file exceeds your current file-size limit. Refresh the file list.")
    if before.st_size > MAX_READ_BYTES:
        raise PreviewUnavailable("Content preview is limited to files up to 2 MiB. Your export limits are unchanged.")
    warnings = []
    if respect_gitignore and entry.path in git_ignored(root, [entry.path], warnings):
        raise PreviewUnavailable("This file is now Git-ignored. Refresh the file list.")
    limit = min(max_file_bytes, MAX_READ_BYTES)
    with path.open("rb") as handle:
        opened = os.fstat(handle.fileno())
        if (before.st_dev, before.st_ino) != (opened.st_dev, opened.st_ino):
            raise PreviewUnavailable("The file changed while opening. Refresh the file list.")
        data = handle.read(limit + 1)
        after_read = os.fstat(handle.fileno())
    after = checked_path()
    if len(data) > limit:
        raise PreviewUnavailable("The file grew beyond the content-preview limit. Refresh the file list.")
    if (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) != (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns) or opened.st_mtime_ns != after_read.st_mtime_ns:
        raise PreviewUnavailable("The file changed while reading. Refresh the file list.")
    if b"\0" in data:
        raise PreviewUnavailable("Binary files are not displayed.")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise PreviewUnavailable("Only UTF-8 text files can be displayed.") from None
    if any(ord(char) < 32 and char not in "\n\r\t\f" for char in text):
        raise PreviewUnavailable("Binary files are not displayed.")
    if contains_secret(text):
        raise PreviewUnavailable("Possible credentials were detected. The entire file remains hidden.")
    newline = "CRLF" if "\r\n" in text else "CR" if "\r" in text else "LF"
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # Check all read content for credentials before applying display truncation.
    lines = text.splitlines(keepends=True)
    visible = "".join(lines[:MAX_DISPLAY_LINES])
    display = visible.encode("utf-8")[:MAX_DISPLAY_BYTES].decode("utf-8", errors="ignore")
    return FileContent(entry.path, display, len(data), len(lines), display != text, newline)
