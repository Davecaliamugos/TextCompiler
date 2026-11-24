"""Background scan orchestration; all widget changes happen on the UI thread."""

from pathlib import Path
import threading
from tkinter import messagebox

from compile_codebase import preview_tree


class PreviewController:
    def invalidate_preview(self, *_):
        if hasattr(self, "preview_hint") and self._settings_ready:
            self.preview_signature = None
            self.preview_hint.set("Settings changed. Refresh preview to see the current selection.")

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
        self.job_kind = "preview"
        self.set_busy(True)
        self.preview_hint.set("Scanning files and applying the same checks used by export…")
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
        self.preview_panel.set_result(result)
        self.preview_signature = signature if signature == self.scan_signature() else None
        self.preview_hint.set("Preview ready. File contents are not displayed. Export scans again to account for file changes." if self.preview_signature else "Settings changed during the scan. Refresh preview before reviewing the selection.")
        self.status.set(f"Preview ready: {result.included:,} files included; {sum(result.skipped.values()):,} skipped items.")

    def preview_failed(self, error):
        self.set_busy(False)
        self.preview_signature = None
        self.preview_hint.set("Preview failed: " + error)
        self.status.set("Preview failed. Check the folder and settings, then refresh.")
