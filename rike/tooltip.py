"""Balão de explicação que aparece ao parar o mouse em cima de um controle."""
import customtkinter as ctk

from . import theme


class Balloon:
    """Caixinha de texto por cima da janela. `rows`: (texto, tamanho, cor)."""

    def __init__(self, area, rows, x: int, below: int, above: int = None):
        """Abre embaixo (`below`); se não couber na tela, em cima (`above`)."""
        win = self.win = ctk.CTkToplevel(area, fg_color=theme.BORDER)
        win.withdraw()
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        box = ctk.CTkFrame(win, fg_color=theme.SELECTED, corner_radius=0)
        box.pack(padx=1, pady=1)
        for number, (text, size, color) in enumerate(rows):
            theme.label(box, text, size, color, wraplength=360 if len(rows) > 1 else 280, height=size + 6).pack(
                fill="x", padx=12, pady=(8 if number == 0 else 1, 8 if number == len(rows) - 1 else 1))
        win.update_idletasks()
        root = area.winfo_toplevel()
        x = min(x, root.winfo_rootx() + root.winfo_width() - win.winfo_reqwidth() - 8)
        if above is not None and below + win.winfo_reqheight() > win.winfo_screenheight():
            below = above - win.winfo_reqheight()
        win.geometry(f"+{x}+{below}")
        win.deiconify()

    def close(self) -> None:
        self.win.destroy()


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
        self.balloon = Balloon(self.area, [(self.text(), 12, theme.TEXT)], self.area.winfo_rootx(),
                               self.area.winfo_rooty() + self.area.winfo_height() + 6)
        self.win = self.balloon.win

    def hide(self) -> None:
        self._cancel()
        if self.win:
            self.win.destroy()
            self.win = None
