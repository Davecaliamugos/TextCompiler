# Changelog

## 1.5.1

- Add several folder exclusions at once using a project-folder checklist. Tick nested folders or use Ctrl/Shift and Space to select a batch.
- Browse project folders lazily, without opening their files or traversing linked or already-excluded folders.
- Exclude `*.sql` by default in scans and exports. Existing profiles inherit the new default while retaining explicit Keep choices.

## 1.5.0

### Desktop redesign

- Layered charcoal and neutral light themes, subtle borders, rounded groups, and a compact sidebar with outline icons and shortcut hints.
- Settings arranged as descriptive rows with right-aligned pickers and native keyboard-accessible switches.
- A single export statistics group and slimmer scrollbars throughout the workspace.
- Split file preview with a searchable explorer, file-type icons, read-only syntax-colored code, line numbers, and a resizable divider.
- Included files are rechecked before content display; skipped files, links, binary data, and possible credentials stay hidden. Content reads and display sizes are bounded independently of export limits.
- Appearance updates preserve project profiles, startup choices, and text scaling. Existing installed and portable preferences remain compatible.

## 1.4.0

### Windows installer

- Per-user setup with Start menu entries, an optional desktop shortcut, and an uninstaller.
- User preferences stored separately from installed program files, preserving settings and project profiles across updates.
- Preferences and exported files retained when uninstalling.
- Portable edition remains available alongside the installer.

### Included app features

- Searchable file-list preview with inclusion decisions, skip reasons, file sizes, and estimated export size.
- Per-project profiles and a searchable recent-project picker.
- System, Light, and Dark themes; text-size choices; startup preferences; and scoped reset controls.
- Local UTF-8 export with default exclusions, protected sensitive-file checks, optional Git ignore handling, and size limits.

### Validation

- 29 automated tests passed.
- Bundled runtime passed a 502-file GUI export with matching preview counts and bytes.
- Isolated installation, shortcut targets, upgrade settings preservation, and uninstall behavior verified.
