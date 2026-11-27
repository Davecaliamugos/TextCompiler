"""Read-only, themed source viewer with a visible-line gutter and light lexing."""

from functools import lru_cache
import keyword
from pathlib import PurePosixPath
import re
import tkinter as tk
from tkinter import font as tkfont, ttk

from appearance import COLORS as C
from ui_components import label


LANGUAGES = {
    ".py": "Python", ".pyw": "Python", ".js": "JavaScript", ".jsx": "JavaScript",
    ".ts": "TypeScript", ".tsx": "TypeScript", ".html": "HTML", ".htm": "HTML",
    ".xml": "XML", ".svg": "XML", ".css": "CSS", ".scss": "SCSS", ".sass": "SCSS",
    ".json": "JSON", ".md": "Markdown", ".mdx": "Markdown", ".go": "Go", ".rs": "Rust",
    ".java": "Java", ".kt": "Kotlin", ".cs": "C#", ".c": "C", ".h": "C/C++",
    ".cpp": "C++", ".hpp": "C++", ".php": "PHP", ".rb": "Ruby", ".sh": "Shell",
    ".ps1": "PowerShell", ".sql": "SQL", ".yaml": "YAML", ".yml": "YAML", ".toml": "TOML",
}
KEYWORDS = set(keyword.kwlist) | set("const let var function async await export default class interface extends implements import from return if else for while switch case break continue new this super static public private protected readonly void null true false undefined try catch finally throw typeof instanceof package namespace using struct enum fn pub use mod impl match mut self Self func defer select range nil val fun override in as is and or not async await SELECT FROM WHERE JOIN ORDER BY INSERT UPDATE DELETE CREATE TABLE AS NULL AND OR NOT TRUE FALSE".split())


def language_for(path):
    return LANGUAGES.get(PurePosixPath(path).suffix.lower(), "Plain text")


@lru_cache(maxsize=32)
def lexer(language):
    comments = r"<!--[\s\S]*?-->" if language in ("HTML", "XML") else r"/\*[\s\S]*?\*/"
    if language in ("Python", "Ruby", "Shell", "PowerShell", "YAML", "TOML"):
        comments += r"|\#[^\n]*"
    elif language not in ("HTML", "XML", "CSS", "SCSS", "JSON"):
        comments += r"|//[^\n]*"
    if language == "SQL":
        comments += r"|--[^\n]*"
    strings = r'''"""[\s\S]*?"""|\x27\x27\x27[\s\S]*?\x27\x27\x27|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`'''
    parts = [f"(?P<comment>{comments})", f"(?P<string>{strings})"]
    if language in ("HTML", "XML"):
        parts += [r"(?P<tag></?[A-Za-z][\w:-]*|/?>)", r"(?P<attribute>\b[\w:-]+(?=\s*=))"]
    parts += [r"(?P<number>\b(?:0[xX][0-9A-Fa-f]+|\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)\b)", r"(?P<word>\b[A-Za-z_$][\w$]*\b)"]
    return re.compile("|".join(parts), re.MULTILINE)


def syntax_spans(text, language):
    if language == "Plain text":
        return
    for index, match in enumerate(lexer(language).finditer(text)):
        if index >= 20000:
            break
        role = match.lastgroup
        if role == "word":
            if match.group() in KEYWORDS:
                role = "keyword"
            elif re.match(r"\s*\(", text[match.end():match.end() + 24]):
                role = "function"
            else:
                continue
        yield match.start(), match.end(), role


class CodeViewer(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=C["editor"])
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        self.path = None
        self.line_count = 0
        self.filename = tk.StringVar(value="File preview")
        self.language = tk.StringVar(value="")
        self.information = tk.StringVar(value="Read-only")
        self.header = tk.Frame(self, bg=C["header"], padx=14, pady=11)
        self.header.grid(row=0, column=0, sticky="ew")
        self.header.columnconfigure(0, weight=1)
        self.file_label = label(self.header, textvariable=self.filename, size=13, bold=True)
        self.file_label.grid(row=0, column=0, sticky="w")
        label(self.header, textvariable=self.language, size=11, color=C["muted"]).grid(row=0, column=1, sticky="e", padx=(12, 0))
        self.body = tk.Frame(self, bg=C["editor"])
        self.body.grid(row=1, column=0, sticky="nsew")
        self.body.columnconfigure(1, weight=1)
        self.body.rowconfigure(0, weight=1)
        self.gutter = tk.Canvas(self.body, width=44, bg=C["editor"], highlightthickness=0, bd=0)
        self.gutter.grid(row=0, column=0, sticky="ns")
        self.text = tk.Text(self.body, wrap="none", state="disabled", undo=False, font=("Consolas", -13), bg=C["editor"], fg=C["text"], insertbackground=C["text"], selectbackground=C["tint"], selectforeground=C["text"], relief="flat", bd=0, highlightthickness=0, padx=10, pady=10, tabs=(28,), exportselection=False, width=30, height=8, takefocus=True)
        self.text.grid(row=0, column=1, sticky="nsew")
        self.vertical = ttk.Scrollbar(self.body, orient="vertical", command=self.text.yview)
        self.vertical.grid(row=0, column=2, sticky="ns")
        self.horizontal = ttk.Scrollbar(self.body, orient="horizontal", command=self.text.xview)
        self.horizontal.grid(row=1, column=1, sticky="ew")
        self.text.configure(yscrollcommand=self.scrolled, xscrollcommand=self.horizontal.set)
        self.text.bind("<Configure>", self.redraw_gutter, add="+")
        self.text.bind("<ButtonRelease-1>", self.highlight_line, add="+")
        self.text.bind("<KeyRelease>", self.highlight_line, add="+")
        self.text.bind("<Control-a>", self.select_all)
        self.empty = tk.Frame(self.body, bg=C["editor"])
        self.empty_title = label(self.empty, "Select a file to preview", size=15, bold=True, anchor="center")
        self.empty_title.pack()
        self.empty_detail = label(self.empty, "Included source files open here.\nSkipped files stay hidden.", size=12, color=C["muted"], justify="center", wraplength=260, anchor="center")
        self.empty_detail.pack(pady=(8, 0))
        self.empty.place(relx=.5, rely=.45, anchor="center")
        self.footer = tk.Frame(self, bg=C["header"], padx=12, pady=7)
        self.footer.grid(row=2, column=0, sticky="ew")
        self.info_label = label(self.footer, textvariable=self.information, size=11, color=C["muted"], justify="left")
        self.info_label.pack(side="left", fill="x", expand=True)
        self.bind("<Configure>", self.fit_header)
        self.refresh_appearance(C, 1)

    def fit_header(self, event=None):
        width = event.width if event else self.winfo_width()
        name = PurePosixPath(self.path).name if self.path else "File preview"
        available = max(80, width - self.language_label_width() - 42)
        font = tkfont.Font(font=self.file_label.cget("font"))
        while len(name) > 8 and font.measure(name) > available:
            name = name[:-2]
        self.filename.set(name + "…" if self.path and name != PurePosixPath(self.path).name else name)
        self.empty_detail.configure(wraplength=max(150, width - 75))
        self.info_label.configure(wraplength=max(180, width - 24))

    def language_label_width(self):
        return tkfont.Font(font=("Segoe UI", -11)).measure(self.language.get())

    def placeholder(self, title="Select a file to preview", detail="Included source files open here.\nSkipped files stay hidden."):
        self.path = None
        self.line_count = 0
        self.filename.set("File preview")
        self.language.set("")
        self.information.set("Read-only")
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.configure(state="disabled")
        self.empty_title.configure(text=title)
        self.empty_detail.configure(text=detail)
        self.empty.place(relx=.5, rely=.45, anchor="center")
        self.gutter.delete("all")

    def loading(self, path):
        self.placeholder("Opening file…", "Checking the current file before displaying its contents.")
        self.path = path
        self.filename.set(PurePosixPath(path).name)

    def display(self, content):
        self.path = content.path
        self.line_count = max(1, len(content.text.splitlines()))
        self.filename.set(PurePosixPath(content.path).name)
        self.language.set(language_for(content.path))
        size = f"{content.total_bytes / 1024:.1f} KiB"
        self.information.set(f"Read-only  ·  UTF-8 {content.newline}  ·  {content.total_lines:,} lines  ·  {size}" + ("  ·  Preview truncated" if content.truncated else ""))
        self.empty.place_forget()
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", content.text)
        self.text.configure(state="disabled")
        ranges = {}
        for start, end, role in syntax_spans(content.text, self.language.get()):
            ranges.setdefault(role, []).extend((f"1.0+{start}c", f"1.0+{end}c"))
        for role, positions in ranges.items():
            for start in range(0, len(positions), 1000):
                self.text.tag_add(role, *positions[start:start + 1000])
        self.text.yview_moveto(0)
        self.text.xview_moveto(0)
        self.redraw_gutter()
        self.fit_header()

    def select_all(self, _event=None):
        self.text.tag_add("sel", "1.0", "end-1c")
        return "break"

    def scrolled(self, first, last):
        self.vertical.set(first, last)
        self.redraw_gutter()

    def redraw_gutter(self, _event=None):
        self.gutter.delete("all")
        if not self.path:
            return
        font = tkfont.Font(font=self.text.cget("font"))
        width = max(40, font.measure(str(self.line_count)) + 24)
        self.gutter.configure(width=width)
        line = int(self.text.index("@0,0").split(".")[0])
        while line <= self.line_count:
            bounds = self.text.dlineinfo(f"{line}.0")
            if bounds is None:
                break
            self.gutter.create_text(width - 9, bounds[1], text=str(line), anchor="ne", fill=C["gutter"], font=self.text.cget("font"))
            line += 1

    def highlight_line(self, _event=None):
        self.text.tag_remove("current_line", "1.0", "end")
        if self.path:
            self.text.tag_add("current_line", "insert linestart", "insert lineend+1c")
            self.text.tag_lower("current_line")

    def refresh_appearance(self, palette, scale):
        self.text.configure(bg=palette["editor"], fg=palette["text"], selectbackground=palette["tint"], selectforeground=palette["text"], tabs=(round(28 * scale),))
        self.gutter.configure(bg=palette["editor"])
        for role in ("comment", "string", "keyword", "number", "function", "tag", "attribute"):
            self.text.tag_configure(role, foreground=palette["syntax_" + role])
        self.text.tag_configure("current_line", background=palette["editor_line"])
        self.redraw_gutter()
