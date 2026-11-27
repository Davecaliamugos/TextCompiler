"""Small native Tk controls for the desktop's grouped, understated interface."""

import math
import tkinter as tk

from appearance import COLORS


def rounded_rectangle(canvas, bounds, radius, **options):
    x0, y0, x1, y1 = bounds
    radius = max(0, min(radius, (x1 - x0) / 2, (y1 - y0) / 2))
    return canvas.create_polygon(
        x0 + radius, y0, x1 - radius, y0, x1, y0, x1, y0 + radius,
        x1, y1 - radius, x1, y1, x1 - radius, y1, x0 + radius, y1,
        x0, y1, x0, y1 - radius, x0, y0 + radius, x0, y0,
        smooth=True, splinesteps=24, **options,
    )


class RoundedPanel(tk.Frame):
    def __init__(self, parent, padding=20):
        super().__init__(parent, bg=parent.cget("background"), borderwidth=0)
        self.canvas = tk.Canvas(self, highlightthickness=0, borderwidth=0, bg=self.cget("background"))
        self.canvas.place(x=0, y=0, relwidth=1, relheight=1)
        self.inner = tk.Frame(self, bg=COLORS["surface"], padx=max(0, padding - 10), pady=max(0, padding - 10))
        self.inner.pack(fill="both", expand=True, padx=10, pady=10)
        self.bind("<Configure>", self.draw, add="+")

    def draw(self, _event=None):
        self.canvas.delete("all")
        rounded_rectangle(self.canvas, (0.5, 0.5, max(1, self.winfo_width() - 0.5), max(1, self.winfo_height() - 0.5)), 12, fill=COLORS["surface"], outline=COLORS["border"], width=1)

    def refresh_appearance(self, palette, scale):
        self.canvas.configure(background=self.cget("background"))
        self.draw()


def draw_icon(canvas, name, color):
    """Consistent 20px outline symbols, with no font or bitmap dependency."""
    canvas.delete("all")
    def line(*points):
        canvas.create_line(*points, fill=color, width=1.5, capstyle="round", joinstyle="round")
    if name == "folder":
        line(3, 7, 3, 4, 8, 4, 10, 7, 18, 7, 18, 17, 3, 17, 3, 7)
        line(3, 8, 18, 8)
    elif name == "filter":
        line(3, 5, 18, 5)
        line(6, 10, 15, 10)
        line(9, 15, 12, 15)
    elif name == "preview":
        canvas.create_rectangle(3, 3, 18, 18, outline=color, width=1.4)
        line(7, 3, 7, 18)
        line(10, 7, 15, 7)
        line(10, 11, 15, 11)
        line(10, 15, 13, 15)
    elif name == "export":
        line(10, 3, 10, 13)
        line(6, 9, 10, 13, 14, 9)
        line(3, 13, 3, 18, 18, 18, 18, 13)
    elif name == "settings":
        for y, knob in ((5, 8), (11, 14), (17, 7)):
            line(3, y, 18, y)
            canvas.create_oval(knob - 2, y - 2, knob + 2, y + 2, fill=canvas.cget("background"), outline=color, width=1.4)
    else:
        canvas.create_oval(3, 3, 18, 18, outline=color, width=1.4)
        line(10, 9, 10, 15)
        canvas.create_oval(9.3, 5.3, 10.7, 6.7, fill=color, outline="")


class NavigationItem(tk.Frame):
    """Rounded navigation with a native keyboard-focusable button."""
    def __init__(self, parent, title, command, icon, shortcut=""):
        super().__init__(parent, bg=COLORS["sidebar"], height=42)
        self.selected = False
        self.hovered = False
        self.enabled = True
        self.command = command
        self.icon_name = icon
        self.canvas = tk.Canvas(self, bg=COLORS["sidebar"], highlightthickness=0, borderwidth=0)
        self.canvas.place(x=0, y=0, relwidth=1, relheight=1)
        self.content = tk.Frame(self, bg=COLORS["sidebar"])
        self.content.pack(fill="both", expand=True, padx=9, pady=4)
        self.icon = tk.Canvas(self.content, width=21, height=21, highlightthickness=0, bd=0, bg=COLORS["sidebar"])
        self.icon.pack(side="left", padx=(1, 7))
        self.button = tk.Button(self.content, text=title, command=self.invoke, font=("Segoe UI", -13), relief="flat", bd=0, highlightthickness=0, anchor="w", padx=2, pady=7, cursor="hand2", takefocus=True)
        self.button.pack(side="left", fill="x", expand=True)
        self.shortcut = tk.Label(self.content, text=shortcut, font=("Segoe UI", -10), padx=2)
        self.shortcut.pack(side="right")
        for widget in (self, self.content, self.icon, self.button, self.shortcut):
            widget.bind("<Enter>", lambda _event: self.hover(True), add="+")
            widget.bind("<Leave>", lambda _event: self.hover(False), add="+")
        for widget in (self.icon, self.shortcut):
            widget.bind("<Button-1>", lambda _event: self.invoke())
        self.button.bind("<FocusIn>", lambda _event: self.refresh_appearance(COLORS, self.winfo_toplevel().appearance.scale))
        self.button.bind("<FocusOut>", lambda _event: self.refresh_appearance(COLORS, self.winfo_toplevel().appearance.scale))
        self.bind("<Configure>", lambda _event: self.refresh_appearance(COLORS, self.winfo_toplevel().appearance.scale))
        self.refresh_appearance(COLORS, 1)

    def invoke(self):
        if self.enabled:
            self.command()

    def hover(self, hovered):
        self.hovered = hovered
        self.refresh_appearance(COLORS, self.winfo_toplevel().appearance.scale)

    def set_selected(self, selected):
        self.selected = selected
        self.refresh_appearance(COLORS, self.winfo_toplevel().appearance.scale)

    def configure(self, cnf=None, **kwargs):
        if "state" in kwargs and hasattr(self, "button"):
            self.enabled = kwargs.pop("state") != "disabled"
            self.button.configure(state="normal" if self.enabled else "disabled")
            self.refresh_appearance(COLORS, self.winfo_toplevel().appearance.scale)
        if cnf is not None or kwargs:
            return super().configure(cnf, **kwargs)

    config = configure

    def refresh_appearance(self, palette, scale):
        background = palette["sidebar_selected"] if self.selected else palette["hover"] if self.hovered and self.enabled else palette["sidebar"]
        foreground = palette["disabled_text"] if not self.enabled else palette["text"] if self.selected else palette["sidebar_text"]
        self.canvas.configure(bg=palette["sidebar"])
        self.canvas.delete("all")
        focused = self.focus_get() is self.button
        rounded_rectangle(self.canvas, (1, 1, max(2, self.winfo_width() - 1), max(2, self.winfo_height() - 1)), 9, fill=background, outline=palette["accent"] if focused else background, width=1)
        self.content.configure(bg=background)
        self.icon.configure(bg=background)
        draw_icon(self.icon, self.icon_name, palette["text"] if self.selected else foreground)
        self.button.configure(bg=background, fg=foreground, activebackground=background, activeforeground=palette["text"], disabledforeground=palette["disabled_text"], font=("Segoe UI", -round(13 * scale)))
        self.shortcut.configure(bg=background, fg=palette["muted"], font=("Segoe UI", -round(10 * scale)))


class Switch(tk.Checkbutton):
    """A native checkbutton with a drawn switch, preserving Space/Tab and state."""
    def __init__(self, parent, *, variable, text):
        super().__init__(parent, variable=variable, text=text, indicatoron=False, bd=0, relief="flat", offrelief="flat", overrelief="flat", padx=2, pady=2, highlightthickness=1, takefocus=True, cursor="hand2")
        self.variable = variable
        self._images_key = None
        self._images = ()
        self._trace = variable.trace_add("write", self.changed)
        self.bind("<Destroy>", self.destroyed, add="+")
        self.refresh_appearance(COLORS, 1)

    def changed(self, *_):
        if self.winfo_exists() and self._images:
            offset = 2 if str(self.cget("state")) == "disabled" else 0
            super().configure(image=self._images[offset], selectimage=self._images[offset + 1])

    def configure(self, cnf=None, **kwargs):
        result = super().configure(cnf, **kwargs)
        if "state" in kwargs and getattr(self, "_images", ()):
            self.changed()
        return result

    config = configure

    def destroyed(self, event):
        if event.widget is self:
            self.variable.trace_remove("write", self._trace)

    def refresh_appearance(self, palette, scale):
        # Keep the previous Tcl images alive until the widget has adopted the
        # replacements; configuring other options also validates its image.
        previous_images = self._images
        key = (palette["surface"], palette["primary"], palette["input_border"], scale)
        if self._images_key != key:
            self._images = tuple(self.draw_switch(palette, scale, checked, disabled) for disabled, checked in ((False, False), (False, True), (True, False), (True, True)))
            self._images_key = key
        self.configure(bg=palette["surface"], activebackground=palette["surface"], selectcolor=palette["surface"], highlightbackground=palette["surface"], highlightcolor=palette["accent"])
        self.changed()

    def draw_switch(self, palette, scale, checked, disabled):
        width, height = round(42 * scale), round(24 * scale)
        image = tk.PhotoImage(master=self, width=width, height=height)
        background = tuple(int(palette["surface"][i:i + 2], 16) for i in (1, 3, 5))
        track = palette["primary"] if checked else palette["input_border"]
        track = tuple(int(track[i:i + 2], 16) for i in (1, 3, 5))
        knob_x = width - height / 2 if checked else height / 2
        radius, knob_radius = height / 2 - 1, height / 2 - 3
        rows = []
        for y in range(height):
            row = []
            for x in range(width):
                samples = []
                for dx, dy in ((.25, .25), (.75, .25), (.25, .75), (.75, .75)):
                    px, py = x + dx, y + dy
                    nearest = max(height / 2, min(width - height / 2, px))
                    color = track if math.hypot(px - nearest, py - height / 2) <= radius else background
                    if math.hypot(px - knob_x, py - height / 2) <= knob_radius:
                        color = (250, 250, 252)
                    if disabled:
                        color = tuple(round(a * .45 + b * .55) for a, b in zip(color, background))
                    samples.append(color)
                color = tuple(round(sum(sample[i] for sample in samples) / len(samples)) for i in range(3))
                row.append("#%02x%02x%02x" % color)
            rows.append("{" + " ".join(row) + "}")
        image.put(" ".join(rows))
        return image
