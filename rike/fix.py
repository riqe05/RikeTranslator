"""Janelinha para corrigir uma tradução ou o nick de um jogador."""
import customtkinter as ctk

from . import theme
from .i18n import tr


class Fix:
    def __init__(self, root, title: str, shown: str, current: str, hint: str, save, forget=None):
        """`shown`: o que se quer corrigir. `save(texto)` guarda; `forget`, se houver, desfaz uma correção antiga."""
        self.save = save
        win = self.win = ctk.CTkToplevel(root, fg_color=theme.BG)
        win.title(title)
        win.resizable(False, False)
        win.transient(root)
        theme.label(win, title, 17, bold=True).pack(fill="x", padx=20, pady=(16, 2))
        if shown:
            theme.label(win, shown, 14, theme.MUTED, wraplength=460).pack(fill="x", padx=20, pady=(0, 8))
        self.entry = theme.entry(win, width=480, height=42)
        self.entry.pack(padx=20)
        self.entry.insert(0, current)
        theme.label(win, hint, 12, theme.MUTED, wraplength=460).pack(fill="x", padx=20, pady=(6, 0))
        row = ctk.CTkFrame(win, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=(12, 18))
        theme.button(row, tr("Salvar"), self.done, primary=True).pack(side="right")
        theme.button(row, tr("Cancelar"), self.close).pack(side="right", padx=10)
        if forget:
            theme.button(row, tr("Esquecer correção"), lambda: (self.close(), forget()), width=150).pack(side="left")
        self.entry.bind("<Return>", lambda _e: self.done())
        win.bind("<Escape>", lambda _e: self.close())
        win.update_idletasks()
        x = root.winfo_rootx() + (root.winfo_width() - win.winfo_reqwidth()) // 2
        win.geometry(f"+{max(0, x)}+{root.winfo_rooty() + 150}")
        win.after(120, self._focus)
        win.after(300, self._icon)  # o CustomTkinter põe o dele depois de 200 ms

    def _focus(self) -> None:
        if self.win.winfo_exists():
            self.win.lift()
            self.entry.focus_force()
            self.entry.select_range(0, "end")

    def _icon(self) -> None:
        from .app import set_icon
        if self.win.winfo_exists():
            set_icon(self.win)

    def done(self) -> None:
        text = " ".join(self.entry.get().split())
        if text:
            self.close()
            self.save(text)

    def close(self) -> None:
        self.win.destroy()
