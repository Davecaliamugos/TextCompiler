"""Live app themes and font scaling, shared by the main window and its dialogs."""

import os
import tkinter as tk
from tkinter import ttk


LIGHT = {
    "bg": "#f5f5f7", "surface": "#ffffff", "border": "#e2e2e7",
    "text": "#202024", "muted": "#63636e", "accent": "#275eae",
    "accent_hover": "#194d99", "tint": "#e8eef8", "sidebar": "#ededf0",
    "sidebar_text": "#575761", "sidebar_selected": "#dddde3",
    "green": "#247451", "green_tint": "#e8f4ed", "error": "#af3439",
    "input_border": "#d0d0d8", "hover": "#f0f0f4", "disabled_bg": "#f7f7f9",
    "disabled_text": "#90909b", "primary": "#305faa", "primary_hover": "#244e91",
    "primary_disabled": "#e0e5ee", "primary_disabled_text": "#7d8798",
    "header": "#f8f8fa", "scrollbar": "#c9c9d1",
    "editor": "#fefefe", "editor_line": "#f0f3f8", "gutter": "#777780",
    "syntax_comment": "#73737c", "syntax_string": "#486f30", "syntax_keyword": "#783dad",
    "syntax_number": "#8b5925", "syntax_function": "#226c85", "syntax_tag": "#a14b36", "syntax_attribute": "#506689",
}
DARK = {
    "bg": "#111113", "surface": "#1c1c1f", "border": "#303034",
    "text": "#f0f0f3", "muted": "#a4a4ae", "accent": "#9cbeff",
    "accent_hover": "#c3d7ff", "tint": "#283349", "sidebar": "#19191c",
    "sidebar_text": "#b2b2bc", "sidebar_selected": "#333338",
    "green": "#80cbaa", "green_tint": "#20342b", "error": "#f3a7ac",
    "input_border": "#44444d", "hover": "#29292f", "disabled_bg": "#222226",
    "disabled_text": "#797983", "primary": "#3768b7", "primary_hover": "#4577c6",
    "primary_disabled": "#2b3545", "primary_disabled_text": "#a1acbd",
    "header": "#232327", "scrollbar": "#484850",
    "editor": "#161619", "editor_line": "#22252d", "gutter": "#82828e",
    "syntax_comment": "#92929f", "syntax_string": "#b5ca92", "syntax_keyword": "#c7a6e8",
    "syntax_number": "#e0b989", "syntax_function": "#8dced5", "syntax_tag": "#dfa58e", "syntax_attribute": "#a2bde2",
}
COLORS = LIGHT.copy()


def system_theme():
    if os.name == "nt":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as key:
                return "Light" if winreg.QueryValueEx(key, "AppsUseLightTheme")[0] else "Dark"
        except OSError:
            pass
    return "Light"


def configure_theme(root):
    scale = getattr(getattr(root, "appearance", None), "scale", 1.0)
    c = COLORS
    font = lambda size, bold=False: ("Segoe UI", -round(size * scale), "bold" if bold else "normal")
    style = ttk.Style(root)
    if style.theme_use() != "clam":
        style.theme_use("clam")
    style.configure("TFrame", background=c["bg"])
    style.configure("Card.TFrame", background=c["surface"])
    style.configure("TLabel", background=c["bg"], foreground=c["text"], font=font(14))
    style.configure("TButton", font=font(13), padding=(13, 7), background=c["surface"], foreground=c["text"], borderwidth=1, bordercolor=c["input_border"], lightcolor=c["input_border"], darkcolor=c["input_border"], relief="flat", focusthickness=1, focuscolor=c["accent"])
    style.map("TButton", background=[("active", c["hover"]), ("disabled", c["disabled_bg"])], foreground=[("disabled", c["disabled_text"])])
    style.configure("Accent.TButton", background=c["primary"], foreground="white", bordercolor=c["primary"], lightcolor=c["primary"], darkcolor=c["primary"], font=font(13, True))
    style.map("Accent.TButton", background=[("disabled", c["primary_disabled"]), ("active", c["primary_hover"])], foreground=[("disabled", c["primary_disabled_text"]), ("!disabled", "white")])
    style.configure("Compact.TButton", font=font(13), padding=(10, 5))
    style.configure("TEntry", padding=(11, 9), fieldbackground=c["header"], foreground=c["text"], bordercolor=c["input_border"], lightcolor=c["input_border"], darkcolor=c["input_border"], insertcolor=c["text"])
    style.map("TEntry", bordercolor=[("focus", c["accent"])], fieldbackground=[("disabled", c["disabled_bg"]), ("readonly", c["disabled_bg"])], foreground=[("disabled", c["muted"])])
    style.configure("TCombobox", padding=(10, 8), fieldbackground=c["surface"], background=c["surface"], foreground=c["text"], arrowcolor=c["sidebar_text"], bordercolor=c["input_border"], lightcolor=c["input_border"], darkcolor=c["input_border"])
    style.map("TCombobox", fieldbackground=[("readonly", c["surface"]), ("disabled", c["disabled_bg"])], foreground=[("disabled", c["disabled_text"]), ("readonly", c["text"])], selectbackground=[("readonly", c["surface"])], selectforeground=[("readonly", c["text"])], bordercolor=[("focus", c["accent"])])
    style.configure("Preference.TCombobox", padding=(10, 6), bordercolor=c["surface"], lightcolor=c["surface"], darkcolor=c["surface"], arrowcolor=c["muted"])
    style.map("Preference.TCombobox", bordercolor=[("focus", c["accent"]), ("!focus", c["surface"])])
    for name, value in (("font", font(14)), ("background", c["surface"]), ("foreground", c["text"]), ("selectBackground", c["tint"]), ("selectForeground", c["text"])):
        root.option_add(f"*TCombobox*Listbox.{name}", value)
    style.configure("TCheckbutton", background=c["surface"], foreground=c["text"], font=font(14), padding=4, indicatorbackground=c["surface"], indicatorforeground=c["accent"])
    style.map("TCheckbutton", background=[("active", c["surface"])], foreground=[("disabled", c["disabled_text"])])
    style.configure("Treeview", rowheight=round(36 * scale), font=font(13), background=c["surface"], fieldbackground=c["surface"], foreground=c["text"], borderwidth=0, bordercolor=c["surface"], lightcolor=c["surface"], darkcolor=c["surface"])
    style.configure("Treeview.Heading", font=font(12), padding=(10, 9), background=c["header"], foreground=c["muted"], relief="flat")
    style.configure("Projects.Treeview", rowheight=round(42 * scale), font=font(14))
    style.configure("Explorer.Treeview", rowheight=round(29 * scale), font=font(12))
    style.layout("Explorer.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
    style.map("Treeview", background=[("selected", c["tint"])], foreground=[("selected", c["text"])])
    style.configure("TNotebook", background=c["surface"], borderwidth=0, tabmargins=(0, 0, 0, 8))
    style.configure("TNotebook.Tab", font=font(14), padding=(16, 9), background=c["header"], foreground=c["muted"], borderwidth=0)
    style.map("TNotebook.Tab", background=[("selected", c["tint"])], foreground=[("selected", c["accent"])])
    style.configure("Horizontal.TProgressbar", background=c["primary"], troughcolor=c["tint"], borderwidth=0, lightcolor=c["primary"], darkcolor=c["primary"])
    for orientation in ("Vertical", "Horizontal"):
        axis = "ns" if orientation == "Vertical" else "ew"
        style.layout(f"{orientation}.TScrollbar", [(f"{orientation}.Scrollbar.trough", {"sticky": axis, "children": [(f"{orientation}.Scrollbar.thumb", {"expand": 1, "sticky": "nswe"})]})])
        style.configure(f"{orientation}.TScrollbar", background=c["scrollbar"], troughcolor=c["bg"], bordercolor=c["bg"], lightcolor=c["scrollbar"], darkcolor=c["scrollbar"], borderwidth=0, arrowsize=8, width=8)


class Appearance:
    def __init__(self, root, theme="System", text_size=100):
        self.root = root
        root.appearance = self
        self.scale = text_size / 100
        self.mode = system_theme() if theme == "System" else theme
        self.palette = (DARK if self.mode == "Dark" else LIGHT).copy()
        COLORS.update(self.palette)

    def role(self, value, option, preferred=None):
        value = str(value).lower()
        if value == "white":
            value = "#ffffff"
        if preferred and value == self.palette.get(preferred):
            return preferred
        for palette in (self.palette, LIGHT, DARK):
            for key, color in palette.items():
                if color == value:
                    return key
        return None

    def apply(self, theme, text_size):
        # Capture current roles before changing the shared palette.
        self.capture(self.root)
        self.scale = text_size / 100
        self.mode = system_theme() if theme == "System" else theme
        self.palette = (DARK if self.mode == "Dark" else LIGHT).copy()
        COLORS.update(self.palette)
        configure_theme(self.root)
        self.apply_to(self.root, capture=False)

    def capture(self, widget):
        roles = getattr(widget, "_appearance_roles", {})
        for option in ("background", "foreground", "activebackground", "activeforeground", "highlightbackground", "highlightcolor", "insertbackground", "selectbackground", "selectforeground", "disabledforeground"):
            try:
                role = self.role(widget.cget(option), option, roles.get(option))
                if role:
                    roles[option] = role
            except tk.TclError:
                pass
        widget._appearance_roles = roles
        try:
            parts = self.root.tk.splitlist(widget.cget("font"))
            if len(parts) >= 2 and not hasattr(widget, "_appearance_font"):
                widget._appearance_font = (parts[0], int(parts[1]))
        except (tk.TclError, ValueError):
            pass
        for child in widget.winfo_children():
            self.capture(child)

    def apply_to(self, widget, *, capture=True):
        if capture:
            self.capture(widget)
        self._apply_widget(widget)

    def _apply_widget(self, widget):
        for option, role in getattr(widget, "_appearance_roles", {}).items():
            try:
                widget.configure(**{option: self.palette[role]})
            except tk.TclError:
                pass
        base_font = getattr(widget, "_appearance_font", None)
        if base_font:
            try:
                parts = self.root.tk.splitlist(widget.cget("font"))
                widget.configure(font=(base_font[0], round(base_font[1] * self.scale), *parts[2:]))
            except tk.TclError:
                pass
        if isinstance(widget, ttk.Treeview):
            tags = widget.tk.splitlist(widget.tk.call(widget._w, "tag", "names"))
            for tag, role in (("keep", "muted"), ("skip", "muted"), ("include", "green")):
                if tag in tags:
                    widget.tag_configure(tag, foreground=self.palette[role])
        if isinstance(widget, ttk.Combobox):
            self._combobox_popup(widget)
        if isinstance(widget, (tk.Tk, tk.Toplevel)):
            self._title_bar(widget)
        for child in widget.winfo_children():
            self._apply_widget(child)
        refresh = getattr(widget, "refresh_appearance", None)
        if refresh:
            refresh(self.palette, self.scale)

    def _combobox_popup(self, widget):
        popup = str(widget) + ".popdown"
        if not self.root.tk.call("winfo", "exists", popup):
            return
        def walk(path):
            kind = self.root.tk.call("winfo", "class", path)
            if kind == "Listbox":
                self.root.tk.call(path, "configure", "-background", self.palette["surface"], "-foreground", self.palette["text"], "-selectbackground", self.palette["tint"], "-selectforeground", self.palette["text"], "-font", ("Segoe UI", -round(14 * self.scale)))
            elif kind == "Frame":
                self.root.tk.call(path, "configure", "-background", self.palette["surface"])
            for child in self.root.tk.splitlist(self.root.tk.call("winfo", "children", path)):
                walk(child)
        try:
            walk(popup)
        except tk.TclError:
            pass

    def _title_bar(self, window):
        if os.name != "nt":
            return
        try:
            import ctypes
            from ctypes import wintypes
            ctypes.windll.user32.GetParent.restype = wintypes.HWND
            ctypes.windll.user32.GetParent.argtypes = [wintypes.HWND]
            handle = ctypes.windll.user32.GetParent(window.winfo_id())
            ctypes.windll.dwmapi.DwmSetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
            value = ctypes.c_int(self.mode == "Dark")
            ctypes.windll.dwmapi.DwmSetWindowAttribute(handle, 20, ctypes.byref(value), ctypes.sizeof(value))
        except (AttributeError, OSError, tk.TclError):
            pass
