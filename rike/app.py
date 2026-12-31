"""Janela principal do RikeTranslator."""
import ctypes
import gc
import os
import queue
import sys
import threading
import time
import tkinter as tk
import webbrowser
from tkinter import colorchooser, messagebox

from . import tkfix  # noqa: F401  antes de criar qualquer janela
import customtkinter as ctk

from . import __version__, hotkeys, i18n, icons, logs, pages, pirata, theme, update
from .audio import Capture, Segmenter, find_teamspeak
from .config import AUTO, DEFAULT, HOME, LANGUAGES, Config, Dictionary, mentions, save_history
from .corrections import Corrections
from .fix import Fix
from .gamechat import GameChat, Reader, check, grab
from .history import History, Line
from .i18n import tr
from .overlay import Overlay
from .popup import ReplyPopup
from .preview import LivePreview
from .status import StatusPanel
from .selector import Selector
from .tooltip import Tooltip
from .ts3 import Speakers, TS3Query
from .wizard import Wizard

ENGINES = {"offline": "No meu PC", "google": "Google"}
CODES = {code: name for name, (code, _nllb) in LANGUAGES.items()} | {"pt": "Português"}
TABS = ("Ao vivo", *pages.PAGES)
GAME_COLOR = "#f2c14e"
NICKS = HOME / "nicks-do-jogo.json"  # o nicks.json das versões 3.5 podia ter números cortados
HINTS = {  # explicação de cada opção da parte de cima, conforme a escolha
    "Ouvir em": lambda v: "O app descobre o idioma a cada frase. Pode errar em frases curtas." if v == AUTO else
                          "Idioma que as pessoas falam no TeamSpeak. Dá para mudar por pessoa em Pessoas.",
    "No meu PC": "Traduz sem internet. Nada sai do computador.",
    "Google": "Traduz as frases prontas pela internet; se ela falhar, o PC assume. Alivia o PC, mas o texto é "
              "enviado ao Google.",
    "Rápida": "Mostra a legenda mais cedo. Pode cortar frases no meio e usa mais o PC.",
    "Equilibrada": "Meio-termo entre rapidez e tradução boa.",
    "Precisa": "Espera a pessoa terminar de falar. Traduz melhor, mas demora mais.",
}


def shorten(text: str) -> str:
    """Mensagem comprida de chat não toma a legenda inteira."""
    return text if len(text) <= 160 else text[:160].rstrip() + "…"


class App:
    def __init__(self, root):
        self.root = root
        self.config, self.dictionary, self.speakers = Config(), Dictionary(), Speakers()
        self.corrections = Corrections()
        i18n.set_language(self.config["ui_language"])
        self.inbox: queue.SimpleQueue = queue.SimpleQueue()
        self.light = False  # modo dos modelos carregados
        self.recognizer = self.translator = self.pipeline = self.capture = self.ts3 = None
        self.running = self.loading = self.listening = False
        self.after_load: list = []
        # as três bolinhas da lateral: parte -> (texto, estado)
        self.states = {"voice": (tr("Pronto."), "off"), "names": (tr("Desligado"), "off"), "game": (tr("Desligado"), "off")}
        self.settings_tab = "Geral"
        self.sample = None  # prévia da tela Legenda
        self.move_buttons: dict = {}
        self.area_report = None  # conferência da área do chat
        self.checking = False
        self.people: dict = {}
        self.entries: list = []  # Line, desde que o app abriu
        self.session = self.chats = 0
        self.tab = TABS[0]
        self.reply_language = self.config["language"] if self.config["language"] in LANGUAGES else "Turco"
        self.tray = self.wizard = self.hotkeys = None
        self.game = self.selector = None
        self.update_found = None
        self.updating = False
        self.teamspeak = self.auto_started = False  # para "Iniciar e parar junto com o TeamSpeak"
        self.busy_keys: set = set()  # atalhos que outro programa já usa
        self.capturing = None  # atalho que espera as teclas novas
        self.key_rows: dict = {}
        self.main = None
        self.key = tk.StringVar(value=self.config["api_key"])
        self.key.trace_add("write", lambda *_: self.set("api_key", self.key.get().strip()))
        root.title(f"RikeTranslator {__version__}")
        root.geometry("900x640")
        root.minsize(890, 600)
        root.configure(fg_color=theme.BG)
        self.overlay = Overlay(root, self.config)
        self.game_overlay = Overlay(root, self.config, "game_overlay", "⚓ Chat do jogo")
        self.popup = ReplyPopup(root, self)
        self._build()
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.apply_tray()
        gc.disable()
        self._clean_memory()
        self._drain()

    # ---------- visual ----------
    def _build(self) -> None:
        if self.main is not None:
            self.main.destroy()
        main = self.main = ctk.CTkFrame(self.root, fg_color="transparent")
        main.pack(fill="both", expand=True)
        self._sidebar(main)
        content = ctk.CTkFrame(main, fg_color="transparent")
        content.pack(side="left", fill="both", expand=True, padx=(26, 22), pady=(18, 10))
        self.banners = ctk.CTkFrame(content, fg_color="transparent")
        self.error_banner = self.update_banner = None
        self.notice = theme.label(content, "", 13, theme.GREEN, wraplength=630, height=22)
        self.notice.pack(side="bottom", fill="x", pady=(6, 0))
        self.body = ctk.CTkFrame(content, fg_color="transparent")
        self.body.pack(fill="both", expand=True)
        self.live_page = ctk.CTkFrame(self.body, fg_color="transparent")
        self.pages = ctk.CTkFrame(self.body, fg_color="transparent")
        self._live()
        if self.update_found:
            self.show_update(*self.update_found)
        self.show_tab(self.tab)
        self.update_status()

    def _sidebar(self, main) -> None:
        side = ctk.CTkFrame(main, fg_color=theme.SIDE, corner_radius=0, width=212)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        head = ctk.CTkFrame(side, fg_color="transparent")
        head.pack(fill="x", padx=(24, 10), pady=(20, 16))
        theme.label(head, "RikeTranslator", 19, bold=True, height=28).pack(fill="x")
        theme.label(head, tr("versão {v}", v=__version__), 12, theme.MUTED, height=16).pack(fill="x")
        self.nav = {}
        for name in TABS:
            images = icons.nav(name, theme.MUTED), icons.nav(name, theme.ACCENT)
            item = ctk.CTkButton(side, text=" " + tr(name), image=images[0], anchor="w", compound="left", height=42,
                                 corner_radius=10, font=theme.font(15), fg_color="transparent",
                                 hover_color=theme.SELECTED, text_color=theme.SOFT,
                                 command=lambda n=name: self.show_tab(n))
            item.pack(fill="x", padx=14, pady=2)
            self.nav[name] = item, images

        self.start_button = theme.button(side, tr("Parar" if self.running else "Iniciar"), self.toggle,
                                         primary=True, height=46)
        self.start_button.pack(side="bottom", fill="x", padx=14, pady=(10, 18))
        if self.loading:
            self.start_button.configure(state="disabled")
        self.meter = ctk.CTkProgressBar(side, height=4, fg_color=theme.SELECTED, progress_color=theme.ACCENT)
        self.meter.pack(side="bottom", fill="x", padx=20, pady=(8, 0))
        self.meter.set(0)
        self.panel = StatusPanel(side, self.states)

    def _live(self) -> None:
        page = self.live_page
        top = ctk.CTkFrame(page, fg_color="transparent")
        top.pack(fill="x", pady=(0, 10))
        for title, values, current, command, width in (
                ("Ouvir em", [*LANGUAGES, AUTO], self.config["language"], lambda v: self.set("language", v), 136),
                ("Tradução", list(ENGINES.values()), ENGINES.get(self.config["engine"], ENGINES["offline"]),
                 lambda v: self.set("engine", next(k for k, n in ENGINES.items() if n == v)), 160),
                ("Velocidade", list(Segmenter.SPEEDS), self.config["speed"], self.set_speed, 146)):
            card = ctk.CTkFrame(top, fg_color="transparent")
            card.pack(side="left", padx=(0, 14))
            theme.label(card, tr(title), 12, theme.MUTED, height=16).pack(fill="x", padx=9)
            menu = theme.menu(card, values, current, command, width=width, color=theme.BG, font=theme.font(15, True))
            menu.pack(anchor="w")
            names = {tr(v): v for v in values}
            Tooltip(card, lambda t=title, m=menu, n=names: tr(HINTS[t](n[m.get()]) if t in HINTS else HINTS[n[m.get()]]))

        self.split_button = theme.button(top, "", self.toggle_split, width=138, height=32)
        self.split_button.pack(side="right", anchor="s")
        Tooltip(self.split_button, lambda: tr("Mostra tudo na mesma lista." if self.config["split_live"] else
                                              "Mostra o TeamSpeak de um lado e o chat do jogo do outro."))

        reply = ctk.CTkFrame(page, fg_color=theme.CARD, corner_radius=14)
        reply.pack(side="bottom", fill="x", pady=(12, 0))
        theme.label(reply, tr("Resposta rápida: escreva em português e aperte Enter para copiar a tradução"),
                    12, theme.SOFT, bold=True, height=18).pack(fill="x", padx=18, pady=(12, 0))
        row = ctk.CTkFrame(reply, fg_color="transparent")
        row.pack(fill="x", padx=(10, 12), pady=(2, 0))
        self.reply_menu = theme.menu(row, list(LANGUAGES), self.reply_language, self.set_reply_language, width=122,
                                     height=40, color=theme.SELECTED)
        self.reply_menu.pack(side="right", padx=(10, 0))
        self.reply = theme.entry(row, height=40, border_width=0, fg_color=theme.BG, placeholder_text=tr("Escreva aqui…"))
        self.reply.configure(font=theme.font(15))
        self.reply.pack(side="left", fill="x", expand=True)
        self.reply.bind("<Return>", lambda _e: self.send_reply())
        end = ctk.CTkFrame(reply, fg_color="transparent", height=10)
        end.pack(fill="x", padx=16)
        self.live = LivePreview(self, self.reply, reply, end, wrap=470, fill="x", padx=18, pady=(2, 0))
        self.reply.bind("<Key>", lambda e: e.keysym != "Return" and self.notice.configure(text=""), add="+")

        self.lists = None
        self._lists()

    def _lists(self) -> None:
        """Uma lista só, ou TeamSpeak e chat do jogo lado a lado com uma linha que dá para arrastar."""
        if self.lists is not None:
            self.lists.destroy()
        split = self.config["split_live"]
        self.split_button.configure(text=tr("Juntar TS3 / Jogo" if split else "Dividir TS3 / Jogo"))
        self.lists = ctk.CTkFrame(self.live_page, fg_color="transparent")
        self.lists.pack(fill="both", expand=True)
        if not split:
            self.history = self.game_history = History(
                self.lists, self, "O que as pessoas disserem aparece aqui.\nAperte Iniciar para começar.")
        else:
            scale = ctk.ScalingTracker.get_widget_scaling(self.root)
            panes = self.panes = tk.PanedWindow(self.lists, orient="horizontal", bg=theme.SELECTED, bd=0,
                                                sashwidth=int(5 * scale), sashrelief="flat", opaqueresize=True,
                                                sashcursor="sb_h_double_arrow")
            panes.pack(fill="both", expand=True)
            boxes = []
            for title, empty in (("TeamSpeak", "As falas e o chat do TeamSpeak aparecem aqui."),
                                 ("⚓ Chat do jogo", "Ligue a leitura em Chat do jogo para ver as mensagens aqui.")):
                side = tk.Frame(panes, bg=theme.BG)
                panes.add(side, minsize=int(190 * scale), stretch="always")
                theme.label(side, tr(title), 13, theme.MUTED, bold=True, height=20).pack(fill="x", padx=10)
                boxes.append(History(side, self, empty, narrow=True))
            self.history, self.game_history = boxes
            panes.bind("<Configure>", lambda e: panes.after_idle(self._place_line, panes))
            panes.bind("<ButtonRelease-1>", lambda _e: self._keep_line())
        for entry in self.entries[-200:]:
            self._write(entry)

    def _place_line(self, panes) -> None:
        """Mantém a proporção quando a janela muda de tamanho."""
        if panes.winfo_exists() and panes.winfo_width() > 50:
            panes.sash_place(0, int(panes.winfo_width() * self.config["split_ratio"]), 1)

    def _keep_line(self) -> None:
        self.set("split_ratio", round(max(0.2, min(0.8, self.panes.sash_coord(0)[0] / self.panes.winfo_width())), 3))

    def toggle_split(self) -> None:
        self.set("split_live", not self.config["split_live"])
        self._lists()

    def show_tab(self, tab: str) -> None:
        self.stop_capture()
        self.key_rows = {}
        self.tab = tab
        for name, (item, images) in self.nav.items():
            chosen = name == tab
            item.configure(fg_color=theme.SELECTED if chosen else "transparent", image=images[chosen],
                           text_color=theme.TEXT if chosen else theme.SOFT, font=theme.font(15, chosen))
        for child in self.pages.winfo_children():
            child.destroy()
        self.people_frame = self.sample = None
        self.move_buttons = {}
        # Ao vivo nunca é destruída: guarda o que está sendo escrito na resposta
        if tab in pages.PAGES:
            self.live_page.pack_forget()
            self.pages.pack(fill="both", expand=True)
            pages.PAGES[tab](self, self.pages)
        else:
            self.pages.pack_forget()
            self.live_page.pack(fill="both", expand=True)
            self.history.bottom()
            self.game_history.bottom()

    def show_settings(self, group: str) -> None:
        """Troca a aba de Ajustes depois do clique: o botão clicado é recriado junto."""
        self.settings_tab = group
        self.root.after(10, lambda: self.tab == "Ajustes" and self.show_tab("Ajustes"))

    def _line_place(self, line: Line) -> tuple:
        if line.icon.startswith("⚓"):
            return self.game_history, GAME_COLOR
        return self.history, self.config.color_for(line.name.split(" + ")[0])

    def _write(self, line: Line) -> None:
        history, color = self._line_place(line)
        history.write(line, color)

    def _rewrite(self, line: Line) -> None:
        history, color = self._line_place(line)
        history.rewrite(line, color)
        for overlay in self._captions():
            overlay.replace(line.key, f"{line.icon} {line.name}".strip(),
                            shorten(line.text) if line.icon else line.text, line.picture)

    # ---------- frases de Ao vivo ----------
    def _target(self) -> str:
        return "en" if self.config["ui_language"] == "en" else "pt"

    @staticmethod
    def language_name(code: str) -> str:
        return tr(CODES[code]) if code in CODES else code.upper()

    def can_retry(self, line: Line) -> bool:
        return bool(line.source) and line.language != self._target()

    def _other_engine(self, line: Line) -> str:
        """O tradutor que não fez esta frase; o mesmo daria o mesmo resultado."""
        return {"offline": "google", "google": "offline"}.get(line.engine, self.config["engine"])

    def retry_text(self, line: Line) -> str:
        return tr("Traduzir novamente com o Google" if self._other_engine(line) == "google" else
                  "Traduzir novamente no meu PC")

    def retry(self, line: Line, engine: str = "") -> None:
        engine = engine or self._other_engine(line)
        if line.busy or not self.can_retry(line):
            return
        if engine == "offline" and self.translator is None:
            self.load_models(lambda: self.retry(line, engine))
            return
        line.busy = True
        self._rewrite(line)
        target, translator = self._target(), self.translator
        text = pirata.expand(line.source, line.language) if line.icon.startswith("⚓") else line.source

        def work():
            try:
                if engine == "google":  # sem reserva: se falhar, a pessoa precisa saber
                    from .engine import google
                    out = google(text, line.language, target).strip()
                else:
                    out = translator.translate(text, line.language, target, "offline")
                self.post(done, self.dictionary.apply(out) or line.text)
            except Exception as e:
                print(f"[de novo] {type(e).__name__}")
                self.post(failed)

        def done(out):
            line.busy = False
            same = out == line.text
            line.text, line.engine = out, engine
            self._mark(line)
            self._rewrite(line)
            self.notice.configure(text=tr("A tradução saiu igual.") if same else "", text_color=theme.MUTED)

        def failed():
            line.busy = False
            self._rewrite(line)
            self.notice.configure(text=tr("Não consegui traduzir de novo. Confira a internet."), text_color=theme.RED)

        threading.Thread(target=work, daemon=True).start()

    def reply_to(self, line: Line) -> None:
        """Clique numa frase: a resposta rápida passa para o idioma daquela pessoa."""
        name = CODES.get(line.language)
        if name in LANGUAGES:
            self.set_reply_language(name)
            self.reply_menu.set(tr(name))
            self.notice.configure(text=tr("Respondendo a {name} em {language}.", name=line.name, language=tr(name))
                                  if line.name else tr("Responder em {language}", language=tr(name)),
                                  text_color=theme.MUTED)
        self.reply.focus_set()

    def line_menu(self, line: Line, x: int, y: int) -> None:
        """Botão direito numa frase."""
        menu = tk.Menu(self.root, tearoff=False, bg=theme.CARD, fg=theme.TEXT, activebackground=theme.SELECTED,
                       activeforeground=theme.TEXT, bd=0, font=(theme.FAMILY, 10))
        if CODES.get(line.language) in LANGUAGES:
            menu.add_command(label=tr("Responder em {language}", language=self.language_name(line.language)),
                             command=lambda: self.reply_to(line))
        if self.can_retry(line):
            menu.add_command(label=self.retry_text(line), command=lambda: self.retry(line))
            menu.add_command(label=tr("Corrigir tradução…"), command=lambda: self.fix_text(line))
        if line.who:
            menu.add_command(label=tr("Corrigir nick…"), command=lambda: self.fix_nick(line))
        menu.add_command(label=tr("Copiar tradução"), command=lambda: self._copy_text(line.text))
        if line.source:
            menu.add_command(label=tr("Copiar frase original"), command=lambda: self._copy_text(line.source))
        try:
            menu.tk_popup(x, y)
        finally:
            menu.grab_release()

    def _copy_text(self, text: str) -> None:
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.notice.configure(text=tr("Copiado!"), text_color=theme.GREEN)

    def fix_text(self, line: Line) -> Fix:
        target = self._target()

        def save(text):
            self.corrections.set_phrase(line.source, line.language, target, text)
            for other in self.entries:
                if other.language == line.language and other.source and \
                        self.corrections.phrase(other.source, other.language, target) == text:
                    other.text, other.engine = text, ""
                    self._mark(other)
                    self._rewrite(other)
            self.notice.configure(text=tr("Pronto. Essa frase vai sair sempre assim."), text_color=theme.GREEN)

        def forget():
            self.corrections.set_phrase(line.source, line.language, target, "")
            self.retry(line, self.config["engine"])

        fixed = self.corrections.phrase(line.source, line.language, target)
        return Fix(self.root, tr("Corrigir tradução"), line.source, line.text,
                   tr("Quando essa mesma frase for ouvida ou lida de novo, o app usa a sua tradução."),
                   save, forget if fixed else None)

    def fix_nick(self, line: Line) -> Fix:
        def save(text):
            self.corrections.set_nick(*line.who, text)
            rename(text)
            self.notice.configure(text=tr("Nick corrigido."), text_color=theme.GREEN)

        def forget():
            self.corrections.set_nick(*line.who, "")
            rename(line.who[1])

        def rename(name):
            old = line.name
            for other in self.entries:
                if other.who and other.who[0] == line.who[0] and other.name == old:
                    other.name, other.picture = name, None
                    self._rewrite(other)

        return Fix(self.root, tr("Corrigir nick"), "", line.name,
                   tr("O app lembra do nick pelo número do jogador no chat.") if line.who[0] else "",
                   save, forget if self.corrections.nick(*line.who) else None)

    def _mark(self, line: Line) -> None:
        line.marked = line.notice or (self.config["mark"] and
                                      mentions(self.config["mark_words"], line.text, line.source))

    # ---------- avisos ----------
    def _banner(self, text: str, color: str, action: str, command):
        banner = ctk.CTkFrame(self.banners, fg_color=theme.CARD, corner_radius=10, border_width=1, border_color=color)
        self.banners.pack(fill="x", pady=(0, 10), before=self.body)
        banner.pack(fill="x", pady=(6, 0))
        theme.button(banner, "✕", lambda: self.close_banner(banner), width=28, height=28).pack(side="right", padx=(0, 8), pady=6)
        theme.button(banner, action, command, height=28).pack(side="right", padx=8, pady=6)
        theme.label(banner, text, 14, wraplength=360).pack(side="left", padx=12, pady=6)
        return banner

    def close_banner(self, banner) -> None:
        if banner is self.update_banner:
            self.update_found = None
        banner.destroy()
        if not self.banners.winfo_children():
            self.banners.pack_forget()

    def show_error(self) -> None:
        if self.error_banner is None or not self.error_banner.winfo_exists():
            self.error_banner = self._banner(tr("Algo deu errado."), theme.RED, tr("Copiar registro de erro"),
                                             self.copy_log)

    def show_update(self, version: str, url: str, file: tuple = None) -> None:
        self.update_found = (version, url, file)
        self.update_banner = self._banner(
            tr("Versão {v} disponível", v=version), theme.ACCENT, tr("Atualizar" if file else "Baixar"),
            lambda: self.install_update(version, url, *file) if file else webbrowser.open(url))

    def install_update(self, version: str, url: str, address: str, sha256: str) -> None:
        """Baixa a versão nova numa pasta ao lado desta, abre e fecha a atual."""
        if self.updating:
            return
        self.updating = True
        self.notice.configure(text=tr("Baixando a versão {v}...", v=version), text_color=theme.MUTED)

        def work():
            try:
                folder = update.install(version, address, sha256)
                self.post(done, folder)
            except Exception as e:
                print(f"[atualizar] {type(e).__name__}: {e}")
                self.post(failed)

        def done(folder):
            update.open_folder(folder)
            self.close()

        def failed():
            self.updating = False
            self.notice.configure(text=tr("Não consegui atualizar sozinho. Abri a página para você baixar."),
                                  text_color=theme.RED)
            webbrowser.open(url)

        threading.Thread(target=work, daemon=True).start()

    def set_state(self, part: str, note: str, state: str) -> None:
        """`part`: voice, names ou game; `state`: on (verde), wait (laranja), bad (vermelho) ou off (cinza)."""
        self.states[part] = note, state
        self.panel.show(part, note, state)

    def update_status(self) -> None:
        note, state = self.states["voice"]
        self.set_state("voice", note, "on" if self.listening else "wait" if self.loading else
                       "bad" if self.running or state == "bad" else "off")
        color = theme.GREEN if self.listening else theme.RED
        if self.tray and getattr(self, "tray_color", None) != color:
            self.tray_color = color
            self.tray.set_color(color)

    def set_status(self, text: str, state: str = "") -> None:
        self.states["voice"] = text, state
        self.update_status()

    def set_listening(self, on: bool) -> None:
        self.listening = on and self.running
        self.update_status()

    def set_names(self, text: str) -> None:
        self.set_state("names", text, "on" if text == tr("Conectado") else "bad")

    def set_level(self, level: float) -> None:
        self.meter.set(min(1, level * 3))

    # ---------- ações ----------
    def set(self, key, value) -> None:
        if self.config[key] != value:
            self.config[key] = value
            self.config.save()

    def set_look(self, key: str, value: int) -> None:
        if value != self.config[key]:
            self.set(key, value)
            self._refresh_captions()

    def _captions(self) -> list:
        """As legendas em uso: a da voz e, se separada, a do chat do jogo."""
        return [self.overlay] + ([self.game_overlay] if self.config["game_place"] == "separado" else [])

    def _refresh_captions(self) -> None:
        """A prévia da tela Legenda muda na hora; as legendas que já estão na tela do jogo também."""
        for overlay in self._captions():
            overlay.apply_alpha()
            overlay.draw()
        if self.sample:
            self.sample.draw()

    def set_game_place(self, place: str, show: bool = True) -> None:
        self.set("game_place", place)
        self.game_overlay.clear()
        self.game_overlay.hidden = self.overlay.hidden
        if place == "separado" and show:
            self.game_overlay.preview()
        self.root.after(10, lambda: self.tab == "Chat do jogo" and self.show_tab(self.tab))

    def move_caption(self, which: str = "voice") -> None:
        """Liga ou desliga o "arrastar" de uma das legendas. A do chat do jogo ganha lugar próprio no primeiro uso."""
        if which == "game" and self.config["game_place"] != "separado":
            self.set_game_place("separado", False)
        overlay = self.game_overlay if which == "game" else self.overlay
        overlay.toggle_moving()
        covering = (self.config["game_chat"] and not overlay.moving and overlay.covers(self.config["chat_region"]))
        self.notice.configure(text=tr("Essa legenda está em cima da área do chat. Mude de lugar para o app conseguir "
                                      "ler as mensagens.") if covering else "", text_color=theme.RED)
        self.refresh_move_buttons()

    def refresh_move_buttons(self) -> None:
        for which, button in self.move_buttons.items():
            moving = (self.game_overlay if which == "game" else self.overlay).moving
            if button.winfo_exists():
                button.configure(text=tr("Fixar aqui") if moving else tr(pages.MOVERS[which]),
                                 fg_color=theme.ACCENT if moving else theme.SELECTED,
                                 hover_color=theme.ACCENT_HOVER if moving else theme.BORDER,
                                 text_color=theme.ON_ACCENT if moving else theme.TEXT)

    def set_speed(self, name: str) -> None:
        self.set("speed", name)
        if self.capture:
            self.capture.segmenter.set_speed(name)

    def set_reply_language(self, name: str) -> None:
        self.reply_language = name
        self.live.refresh()
        if self.popup.win is not None:
            self.popup.live.refresh()

    def set_ui_language(self, code: str) -> None:
        if code == i18n.language:
            return
        self.set("ui_language", code)
        i18n.set_language(code)
        # troca o idioma dos textos que já estão na lateral
        names, game = self.states["names"][1], self.states["game"][1]
        self.states = {"voice": (tr("Ouvindo" if self.listening else "Parado"), ""),
                       "names": (tr("Conectado" if names == "on" else "Desligado"), names if names == "on" else "off"),
                       "game": (tr("Lendo" if game == "on" else "Procurando o chat…" if self.game else "Desligado"),
                                game if game == "on" else "wait" if self.game else "off")}
        self.area_report = None
        self.popup.close()
        if self.tray:
            self.tray.stop()
            self.tray = None
            self.apply_tray()
        self.root.after(10, self._build)

    def choose_background(self) -> None:
        color = colorchooser.askcolor(self.config["background"], title=tr("Cor do fundo da legenda"),
                                      parent=self.root)[1]
        if color:
            self.set_background(color)

    def set_background(self, color: str) -> None:
        self.set("background", color)
        self.swatch.configure(fg_color=color)
        self._refresh_captions()

    def reset_settings(self) -> None:
        if not messagebox.askyesno(tr("Redefinir"), tr("Voltar todos os ajustes ao padrão?\n\nA chave, o idioma "
                                   "do app, o histórico, o dicionário e as correções são mantidos."), parent=self.root):
            return
        self.config.reset()
        self.reply_language = self.config["language"]
        for ignored in self.people.values():
            ignored.set(False)
        if self.capture:
            self.capture.segmenter.set_speed(self.config["speed"])
        self.apply_popup()
        self.apply_keys()
        self.apply_tray()
        self.area_report = None
        self.game_overlay.clear()
        self.overlay.moving = self.overlay.hidden = self.game_overlay.hidden = False
        self._refresh_captions()

        def redraw():
            self._build()
            self.notice.configure(text=tr("Ajustes redefinidos."), text_color=theme.GREEN)

        self.root.after(10, redraw)  # o botão clicado é recriado junto com a tela

    def open(self, path) -> None:
        if not path.suffix:
            path.mkdir(parents=True, exist_ok=True)
        os.startfile(path)

    def copy_log(self) -> None:
        self.root.clipboard_clear()
        self.root.clipboard_append(logs.report(self.config))
        self.notice.configure(text=tr("Registro copiado. Cole na conversa com Ctrl+V."), text_color=theme.GREEN)

    def open_wizard(self) -> None:
        if self.wizard is None:
            self.wizard = Wizard(self)

    def apply_popup(self) -> None:
        if not self.config["popup"]:
            self.popup.close()
        self.apply_keys()

    # ---------- atalhos ----------
    def key_of(self, action: str) -> str:
        return self.config["hotkeys"].get(action, hotkeys.DEFAULT_KEYS[action])

    def keys_in_use(self) -> dict:
        return {action: self.key_of(action) for action in hotkeys.DEFAULT_KEYS if action != "reply" or self.config["popup"]}

    def apply_keys(self) -> None:
        if self.hotkeys:
            self.hotkeys.apply(self.keys_in_use())
        self.refresh_keys()

    def keys_busy(self, actions: set) -> None:
        self.busy_keys = actions
        self.refresh_keys()

    def refresh_keys(self) -> None:
        for action, (button, note) in self.key_rows.items():
            if not button.winfo_exists():
                continue
            waiting = action == self.capturing
            button.configure(text=tr("Aperte as teclas…") if waiting else self.key_of(action) or tr("Nenhum"),
                             text_color=theme.ACCENT if waiting else theme.TEXT)
            note.configure(text=tr("Já é de outro programa.") if action in self.busy_keys and not waiting else "")

    def capture_key(self, action: str) -> None:
        """Espera as teclas novas. Os atalhos ficam desligados para não dispararem durante a escolha."""
        self.capturing = action
        if self.hotkeys:
            self.hotkeys.apply({})
        self.root.focus_set()
        self.root.bind("<KeyPress>", self._key_pressed)
        self.refresh_keys()

    def stop_capture(self) -> None:
        if self.capturing:
            self.capturing = None
            self.root.unbind("<KeyPress>")
            self.apply_keys()

    def _key_pressed(self, event) -> str:
        action = self.capturing
        if event.keysym == "Escape":
            self.stop_capture()
        elif event.keysym == "BackSpace":
            self.set_key(action, "")
        elif combo := hotkeys.pressed(event):
            taken = next((a for a in hotkeys.DEFAULT_KEYS if a != action and self.key_of(a) == combo), None)
            if taken:
                self.notice.configure(text=tr("{keys} já está em: {name}.", keys=combo, name=tr(pages.KEYS[taken])),
                                      text_color=theme.RED)
            else:
                self.notice.configure(text="")
                self.set_key(action, combo)
        return "break"

    def set_key(self, action: str, combo: str) -> None:
        self.set("hotkeys", {**self.config["hotkeys"], action: combo})
        self.stop_capture()

    # ---------- junto com o TeamSpeak ----------
    def watch_teamspeak(self) -> None:
        """Thread que avisa quando o TeamSpeak abre ou fecha, só com a opção ligada."""
        def work():
            while True:
                try:
                    self.post(self.teamspeak_seen, self.config["auto_start"] and find_teamspeak() is not None)
                except Exception as e:
                    print(f"[teamspeak] {type(e).__name__}: {e}")
                time.sleep(4)

        threading.Thread(target=work, daemon=True, name="teamspeak").start()

    def teamspeak_seen(self, open_now: bool) -> None:
        opened, closed = open_now and not self.teamspeak, self.teamspeak and not open_now
        self.teamspeak = open_now
        if not self.config["auto_start"]:
            self.auto_started = False
        elif opened and not self.running and not self.loading:
            self.toggle()
            self.auto_started = True
        elif not open_now and self.running and (closed or self.auto_started):
            self.auto_started = False
            self.stop()

    def apply_tray(self) -> None:
        if self.config["tray"] and self.tray is None:
            try:
                from .tray import Tray
                self.tray_color = theme.GREEN if self.listening else theme.RED
                self.tray = Tray(self.tray_color, lambda action: self.post(self.on_tray, action))
            except Exception as e:
                print(f"[bandeja] {type(e).__name__}: {e}")
        elif not self.config["tray"] and self.tray is not None:
            self.tray.stop()
            self.tray = None

    def on_tray(self, action: str) -> None:
        if action == "open":
            self.root.deiconify()
            self.root.lift()
            self.root.focus_force()
        elif action == "start":
            self.toggle()
        else:
            self.close()

    def post(self, fn, *args) -> None:
        """Único jeito de outra thread mexer na janela."""
        self.inbox.put((fn, args))

    def _clean_memory(self, turn: int = 1) -> None:
        """A limpeza automática pode cair em outra thread e apagar uma fonte da janela dali:
        a thread espera a janela, a janela espera a thread, e o app congela. Aqui ela roda só na janela."""
        gc.collect(2 if turn % 30 == 0 else 1)
        self.root.after(2000, self._clean_memory, turn + 1)

    def _drain(self) -> None:
        while not self.inbox.empty():
            fn, args = self.inbox.get()
            try:
                fn(*args)
            except Exception as e:
                print(f"[janela] {type(e).__name__}: {e}")
        self.root.after(30, self._drain)

    def on_key(self, action: str) -> None:
        if action == "reply":
            if self.config["popup"]:
                self.popup.open()
            return
        if action == "start":
            self.toggle()
        elif action == "move":
            self.move_caption()
        elif action == "repeat":
            for overlay in self._captions():
                overlay.repeat()
        else:
            hidden = not self.overlay.hidden
            for overlay in (self.overlay, self.game_overlay):
                overlay.hidden = hidden
                overlay.draw()

    def add_person(self, name: str) -> None:
        if name in self.people:
            return
        self.people[name] = tk.BooleanVar(value=name in self.config["ignored"])
        if self.people_frame is not None:
            pages.person(self, name)

    def set_person_language(self, name: str, language: str) -> None:
        chosen = {n: v for n, v in self.config["people_languages"].items() if n != name}
        if language != DEFAULT:
            chosen[name] = language
        self.set("people_languages", chosen)

    def _save_ignored(self) -> None:
        unseen = [n for n in self.config["ignored"] if n not in self.people]
        self.set("ignored", unseen + [n for n, v in self.people.items() if v.get()])

    def load_models(self, then) -> None:
        self.after_load.append(then)
        if self.loading:
            return
        self.loading = True
        self.start_button.configure(state="disabled")
        self.set_status(tr("Carregando os modelos. Na primeira vez são alguns GB de download..."))

        light = self.config["light_mode"]
        if light != self.light:  # solta os modelos do outro modo antes de carregar
            self.recognizer = self.translator = self.pipeline = self.capture = None
            gc.collect()

        def work():
            try:
                from .engine import Offline, Recognizer, Translator
                self.recognizer = self.recognizer or Recognizer(light)
                self.translator = self.translator or Translator(
                    Offline(self.recognizer.gpu, light, later=light and self.config["engine"] == "google"))
                self.light = light
                self.post(self._loaded, None)
            except Exception as e:
                print(f"[modelos] {type(e).__name__}: {e}")
                self.recognizer = self.translator = None  # não mistura modelos dos dois modos
                self.post(self._loaded, e)

        threading.Thread(target=work, daemon=True).start()

    def _loaded(self, error) -> None:
        self.loading = False
        self.start_button.configure(state="normal")
        waiting, self.after_load = self.after_load, []
        if error:
            self.set_status(tr("Não consegui carregar os modelos: {e}", e=error), "bad")
            self.show_error()
            return
        self.set_status(tr("Pronto."))
        for then in waiting:
            then()

    def toggle(self) -> None:
        if self.loading:
            return
        if self.running:
            self.stop()
        elif self.translator is None or self.light != self.config["light_mode"]:
            self.load_models(self.start)
        else:
            self.start()

    def start(self) -> None:
        if self.running:
            return
        from .pipeline import Pipeline
        self.running = True
        self.session += 1
        session = self.session
        self.overlay.captions.clear()
        self.game_overlay.captions.clear()

        self.set_state("names", tr("Conectando…"), "wait")

        def status(text):
            self.post(self.set_status, text)

        def failed(text):
            self.post(self.set_status, text)
            self.post(self.show_error)

        self.pipeline = Pipeline(self.config, self.speakers, self.dictionary, self.recognizer, self.translator,
                                 lambda c: self.post(self.show_caption, session, c), failed,
                                 self.corrections)
        self.capture = Capture(self.speakers, lambda n: n in self.config["ignored"], self.pipeline.push, status,
                               lambda level: self.post(self.set_level, level),
                               lambda on: self.post(self.set_listening, on), lambda: self.post(self.show_error))
        self.ts3 = TS3Query(self.config["api_key"], self.speakers,
                            lambda text: self.post(self.set_names, text),
                            lambda name: self.post(self.add_person, name),
                            lambda *message: self.on_chat(session, *message))
        self.capture.segmenter.light = self.light
        self.capture.segmenter.set_speed(self.config["speed"])
        self._give_way(self.light)
        for thread in (self.pipeline, self.ts3, self.capture):
            thread.start()
        self.start_button.configure(text=tr("Parar"))
        self.apply_game_chat(False)
        if not self.recognizer.gpu:
            self.notice.configure(text=tr("Sem placa NVIDIA.") if self.light else
                                  tr("Sem placa NVIDIA. Se ficar lento, ligue o Modo leve em Ajustes."),
                                  text_color=theme.MUTED)

    @staticmethod
    def _give_way(light: bool) -> None:
        """No modo leve, o jogo passa na frente quando o processador está cheio."""
        if sys.platform != "win32":
            return
        try:
            import psutil
            psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS if light else psutil.NORMAL_PRIORITY_CLASS)
        except Exception as e:
            print(f"[prioridade] {type(e).__name__}: {e}")

    def on_chat(self, session: int, name: str, text: str, general: bool = False, poke: bool = False) -> None:
        """Chamado pela thread do TeamSpeak."""
        if (session == self.session and self.running and self.config["chat"] and name not in self.config["ignored"]
                and (self.config["chat_general"] or not general)):
            self.pipeline.push_chat(name, text, general, poke)

    # ---------- chat do jogo ----------
    def apply_game_chat(self, ask: bool = True) -> None:
        """Liga ou desliga a leitura conforme os Ajustes; sem área marcada, pede uma."""
        self._stop_game_chat()
        if not self.config["game_chat"]:
            self.set_state("game", tr("Desligado"), "off")
            return
        if not self.config["chat_region"]:
            self.set_state("game", tr("Falta marcar a área"), "bad")
            if ask:
                self.select_area()
            return
        if not self.running:
            self.set_state("game", tr("Parado"), "off")
            return
        self.set_state("game", tr("Procurando o chat…"), "wait")
        session, pipeline = self.session, self.pipeline

        def message(name, text):
            if session == self.session and self.running:
                who = game.names.shown.get(name, ("", name)) if name else ()
                wanted = who and self.config["nick_pictures"] and not self.corrections.nick(*who)  # corrigido à mão vale mais
                pipeline.push_game(name, text, who, game.pictures.get(name) if wanted else None)

        def failed(error):
            self.post(self.set_state, "game", tr("Não consegui ler: {e}", e=error), "bad")
            self.post(self.show_error)

        game = self.game = GameChat(lambda: self.config["chat_region"], message, failed, light=self.light,
                             numbered=self.config["chat_numbered"],
                             on_numbered=lambda: self.post(self.set, "chat_numbered", True),
                                    corrections=self.corrections, nicks=NICKS,
                                    on_seen=lambda seen: self.post(self.chat_seen, session, seen))
        self.game.start()

    def chat_seen(self, session: int, seen: bool) -> None:
        """Avisa na lateral quando o chat do jogo sai da vista e quando ele reaparece."""
        if session == self.session and self.running:
            self.set_state("game", *((tr("Lendo"), "on") if seen else (tr("Fora da vista: não dá para ler"), "bad")))

    def _stop_game_chat(self) -> None:
        if self.game:
            self.game.stop()
            self.game = None

    def select_area(self) -> None:
        if self.selector:
            return
        self.root.iconify()  # sai da frente do jogo

        def open_selector():
            self.selector = Selector(self.root, self._area_selected)

        self.root.after(400, open_selector)

    def _area_selected(self, region) -> None:
        self.selector = None
        if region:
            self.check_area(region)  # antes de a janela voltar para a frente do jogo
        else:
            self.root.deiconify()
        if region:
            if region != self.config["chat_region"]:  # a área antiga podia cortar os números dos jogadores
                if self.game:
                    self.game.names.path = None  # não grava de novo ao parar
                NICKS.unlink(missing_ok=True)
            self.set("chat_region", region)
            self.set("chat_numbered", False)
            self.set("game_chat", True)
        elif not self.config["chat_region"]:
            self.set("game_chat", False)
        self.apply_game_chat(False)
        if self.tab == "Chat do jogo":
            self.show_tab("Chat do jogo")
        if region:
            self.notice.configure(text=tr("Área do chat marcada."), text_color=theme.GREEN)

    def check_area(self, region=None) -> None:
        """Fotografa a área com o app fora da frente e mostra o que deu para ler."""
        region = region or self.config["chat_region"]
        if not region or self.checking:
            return
        self.checking = True
        self.area_report = {"busy": True}
        self.root.iconify()

        def shoot():
            try:
                image = grab(region)
            except Exception as e:
                print(f"[área] {type(e).__name__}: {e}")
                image = None
            self.root.deiconify()
            threading.Thread(target=read, args=(image,), daemon=True).start()

        def read(image):
            report = None
            try:
                if image is not None:
                    report = check(image, Reader(self.config["light_mode"]))
            except Exception as e:
                print(f"[área] {type(e).__name__}: {e}")
            self.post(self._area_checked, report)

        self.root.after(350, shoot)

    def _area_checked(self, report) -> None:
        self.checking = False
        self.area_report = report or {"failed": True}
        if self.tab == "Chat do jogo":
            self.show_tab(self.tab)

    def stop(self) -> None:
        self.running = self.listening = False
        self._stop_game_chat()
        for thread in (self.capture, self.ts3, self.pipeline):
            thread.stop()
        self.speakers.clear()
        self.start_button.configure(text=tr("Iniciar"))
        self.set_status(tr("Parado"))
        self.set_state("names", tr("Desligado"), "off")
        self.set_state("game", tr("Parado" if self.config["game_chat"] else "Desligado"), "off")
        self.set_level(0)

    def show_caption(self, session: int, caption) -> None:
        if not self.running or session != self.session:
            return
        if caption.chat:
            self.chats += 1
            key, shown = -1 - self.chats, shorten(caption.text)
        else:
            key, shown = session * 100000 + caption.number, caption.text
        icon = "⚓" if caption.game else "✉" if caption.chat else ""
        if caption.general:
            icon += " " + tr("[Geral]")
        if caption.notice:
            icon += " " + (tr("[Anúncio]") if caption.game else "[Poke]")
        if caption.game:
            place = self.config["game_place"]
            overlay = {"junto": self.overlay, "separado": self.game_overlay}.get(place)
        else:
            overlay = None if caption.chat and self.config["chat_history_only"] else self.overlay
        line = Line(time.strftime("%H:%M"), caption.name, caption.text, icon, caption.source, caption.language,
                    caption.engine, caption.who, key, picture=caption.picture, notice=caption.notice,
                    at=time.monotonic())
        self._mark(line)
        if overlay:
            overlay.show(key, caption.name, shown, icon, GAME_COLOR if caption.game else None, line.marked,
                         caption.picture)
        if not caption.final:
            return
        if not caption.chat:
            self.set_status(tr("Ouvindo · atraso {delay} s", delay=f"{caption.delay:.1f}"))
        if caption.game and self.states["game"][1] == "on":
            self.set_state("game", tr("Lendo · última {hour}", hour=line.when), "on")
        save_history(f"{icon} {caption.name}".strip(), caption.text)
        self.entries.append(line)
        self._write(line)
        if self.wizard:
            self.wizard.caption_arrived()

    def translate_reply(self, text: str, done, failed) -> None:
        if self.translator is None:
            self.load_models(lambda: self.translate_reply(text, done, failed))
            return
        self.run_translation(text, LANGUAGES[self.reply_language][0],
                             lambda out: self._copy(out, done), failed)

    def run_translation(self, text: str, target: str, done, failed) -> None:
        """Traduz a resposta noutra thread; `done` e `failed` voltam para a janela."""
        source = i18n.language

        def work():
            try:
                self.post(done, self.translator.translate(text, source, target, self.config["engine"]))
            except Exception as e:
                print(f"[resposta] {type(e).__name__}: {e}")
                self.post(failed, e)

        threading.Thread(target=work, daemon=True).start()

    def _copy(self, text: str, done) -> None:
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        done(text)

    def send_reply(self) -> None:
        text = self.reply.get().strip()
        if not text:
            return
        self.notice.configure(text=tr("Traduzindo..."), text_color=theme.MUTED)

        def done(out):
            self.notice.configure(text=f"{tr('Copiado! Cole no chat com Ctrl+V')}  ({out})", text_color=theme.GREEN)
            self.reply.delete(0, "end")
            self.live.hide()

        def failed(error):
            self.notice.configure(text=tr("Não consegui traduzir a resposta: {e}", e=error), text_color=theme.RED)

        ready = self.live.cached(text)
        if ready is not None:
            self._copy(ready, done)
        else:
            self.translate_reply(text, done, failed)

    def on_close(self) -> None:
        if self.config["tray"] and self.tray is not None:
            self.root.withdraw()
        else:
            self.close()

    def close(self) -> None:
        if self.running:
            self.stop()
        if self.tray:
            self.tray.stop()
        self.config.save()
        self.root.destroy()


def fit_to_screen(root) -> float:
    """Acompanha a escala do Windows, sem deixar a janela maior que a tela."""
    wanted = root.winfo_fpixels("1i") / 96
    scale = max(0.8, min(wanted, (root.winfo_screenheight() - 90) / 660, (root.winfo_screenwidth() - 20) / 900))
    ctk.set_widget_scaling(scale)
    ctk.set_window_scaling(scale)
    return scale


def set_icon(window) -> None:
    """Símbolo do app na janela e na barra de tarefas (Windows)."""
    if sys.platform != "win32":
        return
    try:
        path = HOME / "icone.ico"
        icons.symbol().save(path, sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])
        window.iconbitmap(str(path))
    except Exception as e:
        print(f"[icone] {type(e).__name__}: {e}")


def only_one(wait: float) -> bool:
    """False se o app já estiver aberto. `wait`: segundos de espera pela versão antiga, que está fechando."""
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.restype = ctypes.c_void_p
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    limit = time.monotonic() + wait
    while True:
        handle = kernel.CreateMutexW(None, False, "RikeTranslator")
        if ctypes.get_last_error() != 183:
            return True
        kernel.CloseHandle(handle)
        if time.monotonic() >= limit:
            return False
        time.sleep(0.3)


def main() -> None:
    logs.setup()
    if folder := update.replacement(__version__):  # já atualizou pelo botão: abre a versão nova
        update.open_folder(folder)
        return
    if not only_one(20 if os.environ.pop("RIKE_WAIT", "") else 0):
        i18n.set_language(Config()["ui_language"])
        ctypes.windll.user32.MessageBoxW(
            None, tr("O RikeTranslator já está aberto. Veja o ícone perto do relógio."), "RikeTranslator", 0x40)
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("RikeTranslator")
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass
    ctk.deactivate_automatic_dpi_awareness()
    ctk.set_appearance_mode("dark")
    root = ctk.CTk()
    fit_to_screen(root)
    set_icon(root)
    root.report_callback_exception = lambda kind, value, tb: sys.excepthook(kind, value, tb)
    app = App(root)
    app.hotkeys = hotkeys.Listener(lambda action: app.post(app.on_key, action), app.keys_in_use(),
                                   lambda actions: app.post(app.keys_busy, actions))
    app.hotkeys.start()
    app.watch_teamspeak()
    update.check(__version__, lambda *found: app.post(app.show_update, *found))
    if not app.config["wizard_done"]:
        root.after(600, app.open_wizard)
    root.mainloop()
    os._exit(0)


if __name__ == "__main__":
    main()
