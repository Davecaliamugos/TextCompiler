## Codebase Compiler 1.5.1

Built by Dave. Combine a codebase into one readable text file, with configurable exclusions, a file-list preview, and saved project profiles.

### Choose your download

- **Codebase-Compiler-Setup.exe** — recommended for everyday use. Installs for your Windows account with Start menu entries, an optional desktop shortcut, and an uninstaller. No administrator access or ZIP extraction needed.
- **Codebase-Compiler-Portable.zip** — extract and run the EXE from a writable folder. No installation needed.

Both downloads target 64-bit Windows 10 / 11 and include Python. Git is optional for Git ignore rules. This repository distributes finished app builds and documentation; application source is maintained privately. GitHub's automatic source-code archives contain only the public documentation, not the app.

### In this release

- Select several project folders in one exclusion picker, including nested folders, and add them together.
- SQL files are excluded by default. Existing explicit SQL Keep choices remain saved.
- Refined desktop design with layered charcoal and light themes, a compact sidebar, grouped settings, and native switch controls.
- Split file preview with a searchable explorer, file-type icons, syntax colors, line numbers, and a read-only code viewer.
- Content is rechecked before display; skipped and sensitive files stay hidden. Windows installer updates preserve settings and project profiles.
- Per-project profiles and searchable recent projects.
- System / Light / Dark themes, text sizing, startup preferences, and reset controls.

### Updating

Close the installed app and run the new setup EXE. Preferences remain in `%LOCALAPPDATA%\Codebase Compiler\User Data`. Uninstalling also keeps preferences and exported files.

For portable updates, replace the old EXE in the same folder while keeping `codebase-compiler.settings.json`. See the [user guide](https://github.com/Davecaliamugos/Compiler-Downloads/blob/main/USER-GUIDE.md#move-from-portable-to-installed) for migrating portable preferences into an installation.

### Checks

The release checks cover exports, profiles, themes, switches, protected content reads, and the code viewer, together with a bundled 502-file preview/export check and isolated install/update/uninstall verification. Download `SHA256SUMS.txt` to verify either asset. These builds are unsigned.

Automatic sensitive-file detection is best effort. Review exports before sharing.
