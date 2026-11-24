# Codebase Compiler

Built by Dave · Windows installed edition

Open **Codebase Compiler** from the Start menu or desktop shortcut. Select a project, review exclusions and the file preview, then export to a text file. Python is bundled; no separate Python installation is needed.

Use **Settings** for System / Light / Dark theme, text size, startup preferences, and reset controls. Each project remembers its own exclusions and output preferences.

## Updates and settings

Close the app, then run the newer setup EXE. Windows recognizes the existing installation and updates it in place. Settings and project profiles are stored separately in:

`%LOCALAPPDATA%\Codebase Compiler\User Data\codebase-compiler.settings.json`

Setup never distributes or overwrites your preferences. The uninstaller removes installed program files and shortcuts while keeping your settings and exported files. Use Windows **Settings → Apps → Installed apps** or the Start menu's **Uninstall Codebase Compiler** entry to uninstall.

## Moving from the portable edition

Close both editions. To carry over portable preferences, copy the portable `codebase-compiler.settings.json` into the user-data folder above before first opening the installed app. If the installed app already has preferences you want to keep, back them up before replacing this file. The two editions otherwise keep separate settings.

The app reads code locally. Review exports before sharing; automatic sensitive-file detection is best effort. Git is optional for applying Git ignore rules.
