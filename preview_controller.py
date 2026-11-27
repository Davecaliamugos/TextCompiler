"""Background scan orchestration; all widget changes happen on the UI thread."""

from pathlib import Path
import threading
from tkinter import messagebox

from compile_codebase import preview_tree
from preview_content import PreviewUnavailable, read_preview_content


class PreviewController:
    def invalidate_preview(self, *_):
        if hasattr(self, "preview_hint") and self._settings_ready:
            self.preview_content_request = getattr(self, "preview_content_request", 0) + 1
            self.preview_content_pending = False
            self.preview_signature = None
            self.preview_hint.set("Settings changed. Refresh preview to see the current selection.")
            self.preview_hint_label.grid()
            self.preview_panel.invalidate()

    def scan_signature(self):
        return (self.source.get().strip(), self.output.get().strip(), tuple(self.folder_rules.active_rules()), tuple(self.file_rules.active_rules()), self.gitignore.get(), self.file_mb.get(), self.total_mb.get())

    def settings_changed(self, *_):
        self.invalidate_preview()
        self.schedule_save()

    def export_options(self):
        file_mb, total_mb = float(self.file_mb.get()), float(self.total_mb.get())
        if not (0 < file_mb < float("inf") and 0 < total_mb < float("inf")):
            raise ValueError("Size limits must be finite numbers greater than zero.")
        options = dict(folder_rules=self.folder_rules.active_rules(), file_rules=self.file_rules.active_rules(), respect_gitignore=self.gitignore.get(), max_file_bytes=int(file_mb * 1024 * 1024), max_total_bytes=int(total_mb * 1024 * 1024))
        if min(options["max_file_bytes"], options["max_total_bytes"]) < 1:
            raise ValueError("Size limits must allow at least one byte.")
        return options

    def start_preview(self, *, silent=False):
        if self.busy:
            return
        try:
            source = Path(self.source.get().strip())
            if not self.source.get().strip() or not source.is_dir():
                raise ValueError("Choose a valid project on the Project screen first.")
            options = self.export_options()
            output = Path(self.output.get().strip()) if self.output.get().strip() else source / "codebase.txt"
            if output.suffix.lower() != ".txt":
                raise ValueError("Choose an output filename ending in .txt on the Project screen.")
        except (OSError, ValueError) as error:
            self.preview_hint.set(str(error))
            if not silent:
                messagebox.showerror("Check preview settings", str(error), parent=self.root)
            return
        signature = self.scan_signature()
        self.preview_content_request = getattr(self, "preview_content_request", 0) + 1
        self.preview_content_pending = False
        self.preview_signature = None
        self.preview_panel.clear()
        self.job_kind = "preview"
        self.set_busy(True)
        self.preview_hint.set("Scanning files and applying the same checks used by export…")
        self.preview_hint_label.grid()
        self.status.set("Preparing file preview…")

        def worker():
            try:
                result = preview_tree(source, output, progress=lambda text: self.events.put(("progress", text)), **options)
                self.events.put(("preview_done", (result, signature)))
            except Exception as error:
                self.events.put(("preview_error", str(error)))

        threading.Thread(target=worker, daemon=True).start()

    def preview_finished(self, result, signature):
        self.set_busy(False)
        self.preview_signature = signature if signature == self.scan_signature() else None
        self.preview_panel.set_result(result)
        self.preview_hint.set("Select an included file to read its code. Export scans again before writing." if self.preview_signature else "Settings changed during the scan. Refresh preview before reviewing the selection.")
        if self.preview_signature:
            self.preview_hint_label.grid_remove()
        else:
            self.preview_hint_label.grid()
        self.status.set(f"Preview ready: {result.included:,} files included; {sum(result.skipped.values()):,} skipped items.")

    def preview_failed(self, error):
        self.set_busy(False)
        self.preview_signature = None
        self.preview_hint.set("Preview failed: " + error)
        self.preview_hint_label.grid()
        self.status.set("Preview failed. Check the folder and settings, then refresh.")

    def open_preview_file(self, entry):
        self.preview_content_request = getattr(self, "preview_content_request", 0) + 1
        request = self.preview_content_request
        self.preview_content_pending = False
        if entry is None or not entry.included or entry.kind != "file":
            return
        if self.preview_signature is None or self.preview_signature != self.scan_signature():
            self.preview_panel.invalidate()
            return
        source = Path(self.preview_signature[0])
        options = self.export_options()
        self.preview_content_pending = True
        self.preview_panel.viewer.loading(entry.path)

        def worker():
            try:
                content = read_preview_content(source, entry, **options)
                self.events.put(("preview_content", (request, entry.path, content, None)))
            except PreviewUnavailable as error:
                self.events.put(("preview_content", (request, entry.path, None, str(error))))
            except (OSError, ValueError):
                self.events.put(("preview_content", (request, entry.path, None, "The file could not be read. Refresh the file list and try again.")))

        threading.Thread(target=worker, daemon=True).start()

    def preview_content_finished(self, request, path, content, error):
        if request != getattr(self, "preview_content_request", None):
            return
        self.preview_content_pending = False
        if self.preview_panel.selected_path != path or self.preview_signature is None or self.preview_signature != self.scan_signature():
            return
        if error:
            self.preview_panel.viewer.placeholder("Contents hidden", error)
        else:
            self.preview_panel.viewer.display(content)
