"""Balão de explicação que aparece ao parar o mouse em cima de um controle."""
import customtkinter as ctk

from . import theme


class Tooltip:
    def __init__(self, area, text):
        self.area, self.text = area, text  # `text` é uma função, porque a explicação muda com a opção escolhida
        self.win = self.job = None
        self._bind(area)

    def _bind(self, widget) -> None:
        widget.bind("<Enter>", self._enter, add="+")
        widget.bind("<Leave>", self._leave, add="+")
        widget.bind("<Button-1>", lambda _e: self.hide(), add="+")
        for child in widget.winfo_children():
            if isinstance(child, ctk.CTkBaseClass):
                self._bind(child)

    def _enter(self, _event=None) -> None:
        self._cancel()
        self.job = self.area.after(500, self.show)

    def _leave(self, _event=None) -> None:
        self._cancel()
        x, y = self.area.winfo_pointerxy()
        left, top = self.area.winfo_rootx(), self.area.winfo_rooty()
        if not (left <= x < left + self.area.winfo_width() and top <= y < top + self.area.winfo_height()):
            self.hide()

    def _cancel(self) -> None:
        if self.job:
            self.area.after_cancel(self.job)
            self.job = None

    def show(self) -> None:
        self.job = None
        if self.win or not self.area.winfo_ismapped():
            return
        win = self.win = ctk.CTkToplevel(self.area, fg_color=theme.BORDER)
        win.withdraw()
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        box = ctk.CTkFrame(win, fg_color=theme.SELECTED, corner_radius=0)
        box.pack(padx=1, pady=1)
        theme.label(box, self.text(), 12, theme.TEXT, wraplength=280).pack(padx=12, pady=8)
        win.update_idletasks()
        root = self.area.winfo_toplevel()
        x = min(self.area.winfo_rootx(), root.winfo_rootx() + root.winfo_width() - win.winfo_reqwidth() - 8)
        win.geometry(f"+{x}+{self.area.winfo_rooty() + self.area.winfo_height() + 6}")
        win.deiconify()

    def hide(self) -> None:
        self._cancel()
        if self.win:
            self.win.destroy()
            self.win = None
