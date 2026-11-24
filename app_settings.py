"""Preferences for portable and installed editions, independent of app updates."""

import json
import math
import os
from pathlib import Path
import sys
import tempfile


SETTINGS_FILENAME = "codebase-compiler.settings.json"
INSTALL_MARKER = "codebase-compiler.install"
MAX_SETTINGS_BYTES = 8 * 1024 * 1024
DEFAULT_APP_SETTINGS = {"theme": "System", "text_size": 100, "reopen_last_project": True, "remember_window": True, "window": {}}


def application_directory() -> Path:
    return Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent


def is_installed() -> bool:
    return bool(getattr(sys, "frozen", False)) and (application_directory() / INSTALL_MARKER).is_file()


def installed_settings_path() -> Path:
    local = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    return local / "Codebase Compiler" / "User Data" / SETTINGS_FILENAME


def settings_path() -> Path:
    return installed_settings_path() if is_installed() else application_directory() / SETTINGS_FILENAME


def asset_path(name: str) -> Path:
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / "assets" / name


def next_export_path(path: Path) -> Path:
    """Keep a remembered destination useful after its last export has been written."""
    if not path.exists():
        return path
    number = 2
    while True:
        candidate = path.with_name(f"{path.stem}-{number}{path.suffix}")
        if not candidate.exists():
            return candidate
        number += 1


def project_key(source: str) -> str:
    return os.path.normcase(str(Path(source).resolve()))


def clean_profile(data) -> dict:
    if not isinstance(data, dict):
        return {}
    cleaned = {}
    for key in ("source", "output"):
        value = data.get(key)
        if isinstance(value, str) and len(value) <= 32767 and "\0" not in value:
            cleaned[key] = value.strip()
    for key in ("folder_rules", "file_rules"):
        states = data.get(key)
        if isinstance(states, dict):
            cleaned[key] = {
                name: enabled for name, enabled in list(states.items())[:5000]
                if isinstance(name, str) and 0 < len(name) <= 1024
                and not any(char in name for char in "\0\r\n") and isinstance(enabled, bool)
            }
    if isinstance(data.get("respect_gitignore"), bool):
        cleaned["respect_gitignore"] = data["respect_gitignore"]
    for key in ("file_mb", "total_mb"):
        value = data.get(key)
        if isinstance(value, (str, int, float)) and not isinstance(value, bool):
            try:
                number = float(value)
                if math.isfinite(number) and number >= 1 / (1024 * 1024):
                    cleaned[key] = str(value)
            except (ValueError, OverflowError):
                pass
    return cleaned


def clean_app_settings(data) -> dict:
    cleaned = {**DEFAULT_APP_SETTINGS, "window": {}}
    if not isinstance(data, dict):
        return cleaned
    if data.get("theme") in ("System", "Light", "Dark"):
        cleaned["theme"] = data["theme"]
    if type(data.get("text_size")) is int and data["text_size"] in (100, 115, 130):
        cleaned["text_size"] = data["text_size"]
    for key in ("reopen_last_project", "remember_window"):
        if isinstance(data.get(key), bool):
            cleaned[key] = data[key]
    window = data.get("window")
    if isinstance(window, dict):
        bounds = {"width": (320, 16384), "height": (240, 16384), "x": (-100000, 100000), "y": (-100000, 100000)}
        if all(type(window.get(key)) is int and low <= window[key] <= high for key, (low, high) in bounds.items()):
            cleaned["window"] = {key: window[key] for key in bounds}
            cleaned["window"]["maximized"] = window.get("maximized") is True
    return cleaned


def clean_preferences(data) -> dict:
    if not isinstance(data, dict):
        return {}
    current = clean_profile(data)
    profiles = {}
    saved_profiles = data.get("profiles", {})
    if isinstance(saved_profiles, dict):
        for value in saved_profiles.values():
            profile = clean_profile(value)
            if profile.get("source"):
                try:
                    profiles[project_key(profile["source"])] = profile
                except (OSError, ValueError):
                    pass
    # Version 1 stored only one global selection. Preserve it as its first profile.
    if current.get("source"):
        try:
            profiles[project_key(current["source"])] = current.copy()
        except (OSError, ValueError):
            pass
    return {"version": 3, **current, "profiles": profiles, "app": clean_app_settings(data.get("app"))}


class SettingsStore:
    def __init__(self, path: Path | None = None):
        self.path = Path(path) if path is not None else settings_path()
        self.legacy_path = application_directory() / SETTINGS_FILENAME if path is None and is_installed() else None
        self.load_error = ""
        self.save_error = ""

    def load(self) -> dict:
        try:
            source = self.path
            migrating = not source.exists() and self.legacy_path is not None and self.legacy_path.is_file()
            if migrating:
                source = self.legacy_path
            with source.open("r", encoding="utf-8") as handle:
                text = handle.read(MAX_SETTINGS_BYTES + 1)
            if len(text) > MAX_SETTINGS_BYTES:
                raise ValueError("Preferences file is too large.")
            data = json.loads(text)
            if not isinstance(data, dict):
                raise ValueError("Preferences must contain a JSON object.")
            preferences = clean_preferences(data)
            if migrating:
                self.save(preferences)
            return preferences
        except FileNotFoundError:
            return {}
        except (OSError, ValueError, UnicodeError) as error:
            self.load_error = str(error)
            return {}

    def save(self, preferences: dict) -> bool:
        temporary = None
        try:
            payload = json.dumps(clean_preferences(preferences), indent=2, ensure_ascii=False) + "\n"
            if len(payload.encode("utf-8")) > MAX_SETTINGS_BYTES:
                raise ValueError("Preferences exceed the 8 MiB storage limit.")
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.path.parent, prefix=".codebase-compiler.settings.", suffix=".tmp", delete=False) as handle:
                temporary = Path(handle.name)
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, self.path)
            self.save_error = ""
            return True
        except (OSError, ValueError) as error:
            self.save_error = str(error)
            return False
        finally:
            if temporary is not None:
                try:
                    temporary.unlink(missing_ok=True)
                except OSError:
                    pass
