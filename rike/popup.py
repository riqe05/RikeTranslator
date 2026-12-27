"""Caixinha de resposta por cima do jogo (Ctrl+Alt+T)."""
import ctypes
import sys
import tkinter as tk

import customtkinter as ctk

from . import theme
from .config import LANGUAGES
from .i18n import tr
from .preview import LivePreview


class ReplyPopup:
    def __init__(self, root, app):
        self.root, self.app = root, app
        self.win = None
        self.previous = None

    def open(self) -> None:
        if self.win is not None:
            self._focus()
            return
        if sys.platform == "win32":
            self.previous = ctypes.windll.user32.GetForegroundWindow()
        win = self.win = tk.Toplevel(self.root, bg=theme.BORDER)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        box = ctk.CTkFrame(win, fg_color=theme.BG, corner_radius=0)
        box.pack(padx=1, pady=1)
        row = ctk.CTkFrame(box, fg_color="transparent")
        row.pack(fill="x", padx=14, pady=(10, 4))
        theme.label(row, tr("Responder em"), 13, theme.MUTED).pack(side="left")
        theme.menu(row, list(LANGUAGES), self.app.reply_language, self.app.set_reply_language, width=130).pack(
            side="left", padx=8)
        self.entry = theme.entry(box, width=460, height=42)
        self.entry.pack(padx=14)
        self.note = theme.label(box, tr("Enter copia · Esc fecha"), 12, theme.MUTED)
        self.note.pack(fill="x", padx=16, pady=(4, 10))
        self.live = LivePreview(self.app, self.entry, box, self.note, wrap=320, fill="x", padx=18, pady=(8, 0))
        self.entry.bind("<Return>", lambda _e: self.send())
        win.bind("<Escape>", lambda _e: self.close())
        win.update_idletasks()
        x = (win.winfo_screenwidth() - win.winfo_reqwidth()) // 2
        win.geometry(f"+{x}+{int(win.winfo_screenheight() * 0.62)}")
        self._focus()

    def _focus(self) -> None:
        self.win.deiconify()
        self.win.lift()
        if sys.platform == "win32":
            user = ctypes.windll.user32
            self.win.update_idletasks()
            user.SetForegroundWindow(user.GetAncestor(self.win.winfo_id(), 2))
        self.win.focus_force()
        self.win.after(60, lambda: self.win and self.entry.focus_force())

    def send(self) -> None:
        text = self.entry.get().strip()
        if not text:
            return
        window = self.win
        self.note.configure(text=tr("Traduzindo..."), text_color=theme.MUTED)

        def done(_out):
            if self.win is window:
                self.note.configure(text=tr("Copiado! Cole no chat com Ctrl+V"), text_color=theme.GREEN)
                window.after(1100, lambda: self.win is window and self.close())

        def failed(error):
            if self.win is window:
                self.note.configure(text=tr("Não consegui traduzir a resposta: {e}", e=error), text_color=theme.RED)

        ready = self.live.cached(text)
        if ready is not None:
            self.app._copy(ready, done)
        else:
            self.app.translate_reply(text, done, failed)

    def close(self) -> None:
        if self.win is None:
            return
        self.win.destroy()
        self.win = None
        if sys.platform == "win32" and self.previous:
            ctypes.windll.user32.SetForegroundWindow(self.previous)
