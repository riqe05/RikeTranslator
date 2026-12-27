"""Tela escurecida para arrastar o mouse em volta do chat do jogo."""
import ctypes
import sys
import tkinter as tk

from . import theme
from .i18n import tr


def screen(window) -> tuple:
    """x, y, largura e altura de todos os monitores juntos."""
    if sys.platform == "win32":
        return tuple(ctypes.windll.user32.GetSystemMetrics(i) for i in (76, 77, 78, 79))
    return 0, 0, window.winfo_screenwidth(), window.winfo_screenheight()


class Selector:
    def __init__(self, root, done):
        self.done = done
        x, y, w, h = screen(root)
        win = self.win = tk.Toplevel(root, cursor="crosshair")
        win.overrideredirect(True)
        win.geometry(f"{w}x{h}+{x}+{y}")
        win.attributes("-topmost", True)
        win.attributes("-alpha", 0.4)
        canvas = self.canvas = tk.Canvas(win, bg="#000000", highlightthickness=0)
        canvas.pack(fill="both", expand=True)
        canvas.create_text(root.winfo_screenwidth() // 2 - x, 60 - y, fill="#ffffff", font=("Segoe UI", 16, "bold"),
                           text=tr("Arraste em volta das mensagens do chat do jogo. Esc cancela."))
        self.start = self.box = None
        canvas.bind("<ButtonPress-1>", self._press)
        canvas.bind("<B1-Motion>", self._drag)
        canvas.bind("<ButtonRelease-1>", self._release)
        win.bind("<Escape>", lambda _e: self.finish(None))
        win.after(80, lambda: win.winfo_exists() and win.focus_force())

    def _press(self, event) -> None:
        self.start = (event.x_root, event.y_root, event.x, event.y)
        self.box = self.canvas.create_rectangle(event.x, event.y, event.x, event.y, outline=theme.ACCENT, width=3)

    def _drag(self, event) -> None:
        if self.box:
            self.canvas.coords(self.box, self.start[2], self.start[3], event.x, event.y)

    def _release(self, event) -> None:
        if not self.start:
            return
        x, y = min(self.start[0], event.x_root), min(self.start[1], event.y_root)
        w, h = abs(event.x_root - self.start[0]), abs(event.y_root - self.start[1])
        self.finish([x, y, w, h] if w >= 120 and h >= 60 else None)

    def finish(self, region) -> None:
        self.win.destroy()
        self.done(region)
