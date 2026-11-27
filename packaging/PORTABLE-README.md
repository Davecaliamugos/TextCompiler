# Codebase Compiler — portable Windows edition

**Built by Dave · Version 1.5.1**

Extract this folder, then double-click **Codebase Compiler.exe**. No installer or separate Python installation is required. The app was built for 64-bit Windows.

1. **Project:** choose your source folder with Browse or reopen it with Recent projects. Choose a new `.txt` destination with Save as, then click Review exclusions. Fields show inline guidance for missing folders and existing output filenames.
2. **Exclusions:** search the folder/file rules and click rows to switch between Skip and Keep. Use **+ Folders…** to tick several project subfolders and add them together, or **+ File rule** for a custom pattern. SQL files are skipped by default; change `*.sql` to Keep if needed.
3. **Preview:** the app scans automatically when you open this screen. Search the folder tree or filter Included / Skipped entries. Review each reason and the estimated output size. Refresh after editing files or changing rules.
4. **Export:** click Export text file, then open the result or its folder.

The sidebar shows the builder credit. Click **About** for the author and version information.

**Settings** at the bottom of the sidebar contains:

- **Appearance:** System, Light, or Dark theme and 100%, 115%, or 130% text size. Changes apply immediately throughout the app and its custom dialogs. System mode follows your Windows app theme, including changes while the app is running. Native Windows file pickers and standard message boxes follow Windows appearance.
- **Startup:** choose whether to reopen the last project and remember window size/position. Starting with no project keeps saved profiles available in Recent projects. Restored windows are clamped to an available monitor, including when a previous monitor is disconnected.
- **Reset controls:** reset appearance, startup preferences, or the current project's exclusion/size defaults separately. Project reset asks for confirmation and keeps source files, export paths, other profiles, and app appearance. Appearance and startup resets keep all profiles.

App-wide preferences and project profiles are stored together in the portable settings JSON, with automatic migration from earlier versions. Larger text has scrollable forms; the Settings page can be scrolled with the mouse wheel or scrollbar. Appearance preferences apply across every project.

Each project has its own profile: output path, exclusion choices, custom rules, Git ignore preference, and size limits. Choose a folder with Browse or use Recent projects to switch back. The recent-project dialog separates names from locations and supports search, arrow keys, Enter to open, and Escape to close. Projects are ordered by recent use. New projects start with recommended defaults. Profiles save automatically to `codebase-compiler.settings.json` beside the executable. Earlier saved settings migrate automatically into the last project's profile. Keep the app in a writable folder and move the JSON with the EXE to carry all profiles. Closing also saves pending changes. Existing output filenames are adjusted to avoid overwriting an earlier export.

Preview has a searchable explorer on the left and a read-only code viewer on the right. Select an included file to see its code with line numbers and syntax colors. Skipped content remains hidden. Files are checked again before display, including credential and link checks. Content preview reads files up to 2 MiB and displays at most 128 KiB or 4,000 lines, with a truncation notice; export limits are independent. Excluded folders appear once and are not traversed. Export scans again because files may have changed since preview. The estimated export size includes separators, header, and footer.

Close older app versions before using this update so they cannot overwrite the shared settings file with older preferences.

The app processes source files locally. Environment files, private keys, credential files, detected secrets, links, and binary files remain protected. Review your output before sharing: automatic detection cannot catch every sensitive value.

Git is optional. When Git is installed and your source belongs to a repository, the app can respect Git ignore rules. Without Git, the app still exports using its own exclusions and reports that Git ignore rules could not be applied.

Keyboard: Ctrl+O chooses a folder; Alt+1 / 2 / 3 / 4 switches screens; Ctrl+Enter compiles; Space toggles selected rules. Bulk Skip shown / Keep shown affects only visible search results.

To share the app, distribute the original ZIP or the EXE and this readme. Your preferences contain local paths; do not include your personal settings JSON unless you intend to share them. No signing certificate is included in this development build.
