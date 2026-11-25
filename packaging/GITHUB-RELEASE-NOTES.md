## Codebase Compiler 1.4.0

Built by Dave. Combine a codebase into one readable text file, with configurable exclusions, a file-list preview, and saved project profiles.

### Choose your download

- **Codebase-Compiler-Setup.exe** — recommended for everyday use. Installs for your Windows account with Start menu entries, an optional desktop shortcut, and an uninstaller. No administrator access or ZIP extraction needed.
- **Codebase-Compiler-Portable.zip** — extract and run the EXE from a writable folder. No installation needed.

Both downloads target 64-bit Windows 10 / 11 and include Python. Git is optional for Git ignore rules. This repository distributes finished app builds and documentation; application source is maintained privately. GitHub's automatic source-code archives contain only the public documentation, not the app.

### In this release

- Windows installer with settings and project profiles preserved across updates.
- Searchable file-list preview with inclusion decisions and skip reasons.
- Per-project profiles and searchable recent projects.
- System / Light / Dark themes, text sizing, startup preferences, and reset controls.

### Updating

Close the installed app and run the new setup EXE. Preferences remain in `%LOCALAPPDATA%\Codebase Compiler\User Data`. Uninstalling also keeps preferences and exported files.

For portable updates, replace the old EXE in the same folder while keeping `codebase-compiler.settings.json`. See the [user guide](https://github.com/Davecaliamugos/Compiler-Downloads/blob/main/USER-GUIDE.md#move-from-portable-to-installed) for migrating portable preferences into an installation.

### Checks

29 automated tests passed, along with a bundled 502-file preview/export check and isolated install/update/uninstall verification. Download `SHA256SUMS.txt` to verify either asset. These builds are unsigned.

Automatic sensitive-file detection is best effort. Review exports before sharing.
