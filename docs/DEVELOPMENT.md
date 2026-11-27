# Development

[Back to README](../README.md)

## Source privacy

Keep this repository private. Public downloads and documentation belong only in `Davecaliamugos/Compiler-Downloads`, with their own Git history. See [Publishing](PUBLISHING.md) and the repository policy in `AGENTS.md`.

The local pre-push guard verifies GitHub reports `Davecaliamugos/TextCompiler` as private and blocks a push if verification fails. To enable it in a fresh source checkout:

```powershell
git config core.hooksPath .githooks
```

Do not disable the guard to push source publicly. GitHub privacy settings must also remain private.

## Run and test

Use Python 3.10 or later with Tkinter. App runtime dependencies are all in the standard library; Git is optional for ignore-rule handling.

```powershell
python compiler_ui.py
python -m unittest discover -s tests -v
```

The desktop tests create Tk windows, so run them in a Windows desktop session. The current release was built with 64-bit Python 3.10.11. Standalone Windows builds require PyInstaller; Pillow is used to regenerate the icon.

```powershell
python -m pip install -r requirements-build.txt
```

## Build the portable edition

```powershell
python build_portable.py
```

The script runs the test suite, builds the icon if missing, bundles a windowed single-file executable, and runs it with Python and Git removed from PATH. Its diagnostic verifies themes, text size, resets, startup behavior, independent project profiles, preview decisions, and a 502-file GUI export.

Outputs include the versioned EXE under `portable/`, `Codebase-Compiler-Portable.zip`, and `build/portable-self-test.json`. The ZIP contains only the executable, readme, and executable checksum. Personal preferences are not bundled.

## Build the installer

Get the official [Inno Setup 7 compiler](https://jrsoftware.org/isdl.php). Pass its compiler path, set the `ISCC` environment variable, or put `ISCC.exe` on PATH.

```powershell
python build_installer.py --compiler "C:\path\to\Inno Setup 7\ISCC.exe"
```

This builds and verifies the portable payload first, then creates the versioned setup EXE, readme, and checksum in `installer/`. To reuse an already verified build:

```powershell
python build_installer.py --skip-portable-build --compiler "C:\path\to\Inno Setup 7\ISCC.exe"
```

The skip option requires a passing report matching the exact executable hash and current app version.

The installer uses a stable AppId to recognize upgrades, installs per user, creates Start menu entries and an optional desktop shortcut, and keeps preferences outside the program folder. **Keep the production AppId in `packaging/installer.iss` unchanged across versions.**

## Verify the installer lifecycle

```powershell
python scripts/verify_installer.py
```

Use `ISCC` if the compiler is not discoverable. This compiles two isolated setup versions, then tests installation, shortcut targets, version registration, settings reads through the bundled runtime, GUI/export behavior, and uninstall. Upgrade checks compare the exact settings bytes and loaded project profiles.

Test app, shortcut, and user-data paths live under `build/installer-verify-*`. A separate test-only Windows uninstall entry is removed by cleanup. The production installation is not used. Results are written to `build/installer-verification.json`.

## Project layout

| Files | Responsibility |
| --- | --- |
| `compile_codebase.py` | Exclusion decisions, preview scanning, secret checks, and text export. |
| `compiler_ui.py`, `ui_layout.py`, `ui_components.py` | Desktop application, layout, and shared controls. |
| `desktop_controls.py` | Rounded surfaces, keyboard-focusable navigation, and native switch controls. |
| `preview_controller.py`, `preview_panel.py` | Background preview and searchable file tree. |
| `preview_content.py`, `code_viewer.py` | Protected content reads, syntax colors, and the read-only code viewer. |
| `project_profiles.py`, `project_picker.py` | Per-folder profiles and recent-project search. |
| `folder_picker.py` | Lazy multi-folder checklist and batch folder validation. |
| `app_settings.py`, `settings_controller.py`, `settings_page.py` | Validated preferences, persistence, and settings UI. |
| `appearance.py`, `window_state.py`, `scrollable_page.py` | Themes, window restoration, and scrollable forms. |
| `packaging/`, `build_*.py`, `scripts/` | Icons, Windows packaging, verification, and GitHub staging. |
| `tests/` | Export, preview, settings, profiles, and desktop behavior checks. |

## Prepare a release

Update `VERSION` in `app_info.py`, the numeric and string versions in `packaging/version_info.txt`, the fallback version in `packaging/installer.iss`, and version references in packaging docs and release notes. Rebuild and verify both editions before staging them.

Follow [Publishing a release](PUBLISHING.md) for the staging command, upload filenames, and GitHub steps. Signing requires a publisher certificate; current release artifacts are unsigned.
