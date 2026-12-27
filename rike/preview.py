"""Tradução da resposta enquanto a pessoa digita."""
import customtkinter as ctk

from . import theme
from .config import LANGUAGES
from .i18n import tr

PAUSE = 500  # ms sem digitar antes de traduzir


class LivePreview:
    def __init__(self, app, entry, parent, before, **pack):
        self.app, self.entry, self.before, self.pack = app, entry, before, pack
        self.job = None
        self.sequence = 0
        self.ready = None  # (texto, idioma, tradução)
        self.box = ctk.CTkFrame(parent, fg_color=theme.CARD, corner_radius=10, border_width=1.5,
                                border_color=theme.ACCENT)
        self.title = theme.label(self.box, "", 11, theme.MUTED, height=16)
        self.title.pack(fill="x", padx=12, pady=(6, 0))
        self.result = theme.label(self.box, "", 15, wraplength=420, height=24)
        self.result.pack(fill="x", padx=12)
        self.hint = theme.label(self.box, tr("Enter para copiar"), 11, theme.GREEN, height=16)
        self.hint.pack(fill="x", padx=12, pady=(0, 6))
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

    def _show(self, title: str, result: str, can_copy: bool) -> None:
        self.title.configure(text=title)
        self.result.configure(text=result)
        self.hint.configure(text=tr("Enter para copiar") if can_copy else "")
        self.box.pack(before=self.before, **self.pack)

    def _translate(self, text: str) -> None:
        self.job = None
        language, sequence = self.app.reply_language, self.sequence
        title = tr("{language} · traduzindo enquanto você digita", language=tr(language))
        if self.app.translator is None:
            self._show(title, tr("A prévia aparece depois que os modelos carregarem (aperte Iniciar)."), False)
            return

        def done(out):
            if sequence == self.sequence and self.box.winfo_exists():
                self.ready = (text, language, out)
                self._show(title, out, True)

        def failed(_error):
            if sequence == self.sequence and self.box.winfo_exists():
                self._show(title, tr("Não consegui mostrar a prévia."), False)

        self.app.run_translation(text, LANGUAGES[language][0], done, failed)
