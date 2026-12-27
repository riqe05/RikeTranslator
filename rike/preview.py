"""Tradução da resposta enquanto a pessoa digita."""
import customtkinter as ctk

from . import theme
from .config import LANGUAGES
from .i18n import tr

PAUSE = 500  # ms sem digitar antes de traduzir


class LivePreview:
    def __init__(self, app, entry, parent, before, wrap=420, **pack):
        self.app, self.entry, self.before, self.pack = app, entry, before, pack
        self.job = None
        self.sequence = 0
        self.ready = None  # (texto, idioma, tradução)
        self.box = ctk.CTkFrame(parent, fg_color="transparent")
        self.hint = theme.label(self.box, tr("Enter para copiar"), 12, theme.MUTED, height=20)
        self.hint.pack(side="right", padx=(10, 0))
        self.result = theme.label(self.box, "", 17, theme.ACCENT, wraplength=wrap, height=24)
        self.result.pack(side="left", fill="x", expand=True)
        entry.bind("<KeyRelease>", self._typed, add="+")

    def _typed(self, event) -> None:
        if event.keysym not in ("Return", "Escape"):
            self.refresh()

    def cached(self, text: str):
        """A tradução já mostrada, se ainda vale para este texto e idioma."""
        if self.ready and self.ready[:2] == (text, self.app.reply_language):
            return self.ready[2]
        return None

    def refresh(self) -> None:
        if not self.box.winfo_exists():
            return
        text = self.entry.get().strip()
        self._cancel()
        if not text:
            self.hide()
        elif self.cached(text) is None:
            self.sequence += 1
            self.job = self.box.after(PAUSE, self._translate, text)

    def _cancel(self) -> None:
        if self.job:
            self.box.after_cancel(self.job)
            self.job = None

    def hide(self) -> None:
        self._cancel()
        self.sequence += 1
        self.ready = None
        if self.box.winfo_exists():
            self.box.pack_forget()

    def _show(self, result: str, can_copy: bool) -> None:
        self.result.configure(text=result, text_color=theme.ACCENT if can_copy else theme.MUTED,
                              font=theme.font(17 if can_copy else 13))
        self.hint.configure(text=tr("Enter para copiar") if can_copy else "")
        self.box.pack(before=self.before, **self.pack)

    def _translate(self, text: str) -> None:
        self.job = None
        language, sequence = self.app.reply_language, self.sequence
        if self.app.translator is None:
            self._show(tr("A prévia aparece depois que os modelos carregarem (aperte Iniciar)."), False)
            return

        def done(out):
            if sequence == self.sequence and self.box.winfo_exists():
                self.ready = (text, language, out)
                self._show(out, True)

        def failed(_error):
            if sequence == self.sequence and self.box.winfo_exists():
                self._show(tr("Não consegui mostrar a prévia."), False)

        self.app.run_translation(text, LANGUAGES[language][0], done, failed)
