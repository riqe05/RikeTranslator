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

import customtkinter as ctk

from . import __version__, i18n, logs, theme, update
from .audio import Capture, Segmenter
from .config import AUTO, DEFAULT, HOME, LANGUAGES, Config, Dictionary, save_history
from .gamechat import GameChat
from .i18n import tr
from .overlay import Overlay
from .popup import ReplyPopup
from .preview import LivePreview
from .selector import Selector
from .tooltip import Tooltip
from .ts3 import Speakers, TS3Query
from .wizard import Wizard

ENGINES = {"offline": "No meu PC", "google": "Google (reserva no PC)"}
TABS = ("Histórico", "Pessoas", "Ajustes")
DEFAULT_BACKGROUND = "#0c0d10"
GAME_COLOR = "#f2c14e"
HINTS = {  # explicação de cada opção da parte de cima, conforme a escolha
    "Ouvir em": lambda v: "O app descobre o idioma a cada frase. Pode errar em frases curtas." if v == AUTO else
                          "Idioma que as pessoas falam no TeamSpeak. Dá para mudar por pessoa na aba Pessoas.",
    "No meu PC": "Traduz sem internet. Nada sai do computador.",
    "Google (reserva no PC)": "Traduz as frases prontas pela internet. Alivia o PC, mas o texto é enviado ao Google.",
    "Rápida": "Mostra a legenda mais cedo. Pode cortar frases no meio e usa mais o PC.",
    "Equilibrada": "Meio-termo entre rapidez e tradução boa.",
    "Precisa": "Espera a pessoa terminar de falar. Traduz melhor, mas demora mais.",
}


class App:
    def __init__(self, root):
        self.root = root
        self.config, self.dictionary, self.speakers = Config(), Dictionary(), Speakers()
        i18n.set_language(self.config["ui_language"])
        self.inbox: queue.SimpleQueue = queue.SimpleQueue()
        self.recognizer = self.translator = self.pipeline = self.capture = self.ts3 = None
        self.running = self.loading = self.listening = False
        self.after_load: list = []
        self.status_text, self.names_text = tr("Pronto."), ""
        self.people: dict = {}
        self.entries: list = []  # (hora, nome, texto, ícone: "" voz, ✉ TeamSpeak, ⚓ jogo)
        self.session = self.chats = 0
        self.tab = TABS[0]
        self.reply_language = self.config["language"] if self.config["language"] in LANGUAGES else "Turco"
        self.tray = self.wizard = self.hotkeys = None
        self.game = self.selector = None
        self.update_found = None
        self.main = None
        self.key = tk.StringVar(value=self.config["api_key"])
        self.key.trace_add("write", lambda *_: self.set("api_key", self.key.get().strip()))
        root.title(f"RikeTranslator {__version__}")
        root.geometry("640x790")
        root.minsize(600, 720)
        root.configure(fg_color=theme.BG)
        self.overlay = Overlay(root, self.config)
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
        main.pack(fill="both", expand=True, padx=24, pady=(20, 16))

        top = ctk.CTkFrame(main, fg_color="transparent")
        top.pack(fill="x")
        self.start_button = theme.button(top, tr("Parar" if self.running else "Iniciar"), self.toggle,
                                         primary=True, width=118, height=44)
        self.start_button.pack(side="right")
        if self.loading:
            self.start_button.configure(state="disabled")
        theme.label(top, "RikeTranslator", 25, bold=True, height=30).pack(anchor="w")
        line = ctk.CTkFrame(top, fg_color="transparent")
        line.pack(anchor="w", fill="x")
        theme.label(line, f"v{__version__}", 12, theme.MUTED, height=18).pack(side="left")
        self.dot = theme.label(line, "●", 14, theme.RED, height=18)
        self.dot.pack(side="left", padx=(8, 4))
        self.status = theme.label(line, self.status_text, 12, theme.MUTED, height=18)
        self.status.pack(side="left")
        self.names_status = theme.label(main, self.names_text, 12, theme.MUTED, wraplength=580, height=18)
        self.names_status.pack(fill="x", pady=(2, 0))

        self.banners = ctk.CTkFrame(main, fg_color="transparent")
        self.error_banner = self.update_banner = None

        cards = ctk.CTkFrame(main, fg_color="transparent")
        cards.pack(fill="x", pady=(8, 8))
        self.cards = cards
        if self.update_found:
            self.show_update(*self.update_found)
        for i, (title, values, current, command) in enumerate((
                ("Ouvir em", [*LANGUAGES, AUTO], self.config["language"], lambda v: self.set("language", v)),
                ("Tradução", list(ENGINES.values()), ENGINES.get(self.config["engine"], ENGINES["offline"]),
                 lambda v: self.set("engine", next(k for k, n in ENGINES.items() if n == v))),
                ("Velocidade", list(Segmenter.SPEEDS), self.config["speed"], self.set_speed))):
            cards.grid_columnconfigure(i, weight=1, uniform="cards")
            card = ctk.CTkFrame(cards, fg_color=theme.CARD, corner_radius=10)
            card.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 5, 0 if i == 2 else 5))
            theme.label(card, tr(title), 12, theme.MUTED, height=18).pack(fill="x", padx=14, pady=(8, 0))
            menu = theme.menu(card, values, current, command, width=150, height=28)
            menu.pack(fill="x", padx=6, pady=(0, 6))
            names = {tr(v): v for v in values}
            Tooltip(card, lambda t=title, m=menu, n=names: tr(HINTS[t](n[m.get()]) if t in HINTS else HINTS[n[m.get()]]))

        self.meter = ctk.CTkProgressBar(main, height=4, fg_color=theme.CARD, progress_color=theme.ACCENT)
        self.meter.pack(fill="x", pady=(0, 8))
        self.meter.set(0)

        titles = {tr(t): t for t in TABS}
        tabs = self.tabs = ctk.CTkSegmentedButton(main, values=list(titles), command=lambda v: self.show_tab(titles[v]),
                                      height=38, corner_radius=10, font=theme.font(14, True), fg_color=theme.CARD,
                                      unselected_color=theme.CARD, unselected_hover_color=theme.SELECTED,
                                      selected_color=theme.SELECTED, selected_hover_color=theme.SELECTED,
                                      text_color=theme.TEXT)
        tabs.pack(fill="x")

        reply = ctk.CTkFrame(main, fg_color="transparent")
        reply.pack(side="bottom", fill="x", pady=(10, 0))
        theme.label(reply, tr("Resposta rápida: escreva em português e aperte Enter para copiar a tradução"),
                    13, theme.SOFT, bold=True, wraplength=580).pack(fill="x")
        row = ctk.CTkFrame(reply, fg_color="transparent")
        row.pack(fill="x", pady=(4, 0))
        theme.menu(row, list(LANGUAGES), self.reply_language, self.set_reply_language, width=120,
                   height=42).pack(side="right", padx=(10, 0))
        self.reply = theme.entry(row, height=42, placeholder_text=tr("Escreva aqui…"))
        self.reply.pack(side="left", fill="x", expand=True)
        self.reply.bind("<Return>", lambda _e: self.send_reply())
        self.notice = theme.label(reply, "", 13, theme.GREEN, wraplength=580, height=20)
        self.notice.pack(fill="x", pady=(4, 0))
        self.live = LivePreview(self, self.reply, reply, self.notice, fill="x", pady=(6, 0))
        self.reply.bind("<Key>", lambda e: e.keysym != "Return" and self.notice.configure(text=""), add="+")

        self.pages = ctk.CTkFrame(main, fg_color=theme.CARD, corner_radius=14)
        self.pages.pack(fill="both", expand=True, pady=(8, 0))
        self.show_tab(self.tab)
        self.update_status()

    def show_tab(self, tab: str) -> None:
        self.tab = tab
        self.tabs.set(tr(tab))
        for child in self.pages.winfo_children():
            child.destroy()
        self.history = self.people_frame = None
        {"Histórico": self._history_page, "Pessoas": self._people_page, "Ajustes": self._settings_page}[tab]()

    def _history_page(self) -> None:
        self.history = ctk.CTkTextbox(self.pages, fg_color="transparent", text_color=theme.TEXT, wrap="word",
                                      font=theme.font(14), height=80)
        self.history.pack(fill="both", expand=True, padx=8, pady=8)
        self.history.tag_config("time", foreground=theme.MUTED)
        for entry in self.entries[-200:]:
            self._write(*entry)
        self.history.configure(state="disabled")

    def _write(self, when: str, name: str, text: str, icon: str) -> None:
        if name:
            color = GAME_COLOR if icon == "⚓" else self.config.color_for(name.split(" + ")[0])
            self.history.tag_config(f"c{color}", foreground=color)
            self.history.insert("end", f"{icon} {name}".strip(), f"c{color}")
        self.history.insert("end", f"  {when}\n", "time")
        self.history.insert("end", text + "\n\n")
        self.history.see("end")

    def _people_page(self) -> None:
        self.people_frame = ctk.CTkScrollableFrame(self.pages, fg_color="transparent", height=80)
        self.people_frame.pack(fill="both", expand=True, padx=8, pady=8)
        theme.label(self.people_frame, tr("As pessoas aparecem aqui quando os nomes estiverem ligados.\n"
                                          "Escolha o idioma de cada uma. Padrão é o de \"Ouvir em\".\n"
                                          "Marque quem você NÃO quer legendar."), 12, theme.MUTED).pack(
            fill="x", pady=(0, 8))
        for name in self.people:
            self._person_row(name)

    def _person_row(self, name: str) -> None:
        row = ctk.CTkFrame(self.people_frame, fg_color="transparent")
        row.pack(fill="x", pady=3)
        # os controles primeiro: um nome comprido não os empurra para fora
        theme.switch(row, tr("ignorar"), self.people[name], self._save_ignored).pack(side="right")
        menu = theme.menu(row, [DEFAULT, AUTO, *LANGUAGES], self.config["people_languages"].get(name, DEFAULT),
                          lambda language: self.set_person_language(name, language), width=130)
        menu.configure(fg_color=theme.SELECTED, button_color=theme.SELECTED, button_hover_color=theme.BORDER)
        menu.pack(side="right", padx=12)
        theme.label(row, name, 14, self.config.color_for(name), bold=True).pack(side="left", fill="x", expand=True)

    def _settings_page(self) -> None:
        box = ctk.CTkScrollableFrame(self.pages, fg_color="transparent", height=80)
        box.pack(fill="both", expand=True, padx=6, pady=8)

        def section(title):
            theme.label(box, tr(title).upper(), 12, theme.ACCENT, bold=True).pack(fill="x", pady=(10, 4))

        def note(text, indent=0, pady=(0, 6)):
            theme.label(box, tr(text), 12, theme.MUTED, wraplength=520 - indent, height=16).pack(
                fill="x", padx=(indent, 0), pady=pady)

        def toggle(text, key, hint, after=None):
            variable = tk.BooleanVar(value=self.config[key])

            def changed():
                self.set(key, variable.get())
                if after:
                    after()

            theme.switch(box, tr(text), variable, changed).pack(anchor="w", pady=(4, 0))
            note(hint, 44)

        def row(text):
            line = ctk.CTkFrame(box, fg_color="transparent")
            line.pack(fill="x", pady=3)
            theme.label(line, tr(text), 13, width=190).pack(side="left")
            return line

        def slider(text, key, hint, low, high, command):
            line = row(text)
            value = theme.label(line, str(self.config[key]), 13, theme.MUTED, width=34)
            value.pack(side="right", padx=(8, 4))

            def moved(v):
                value.configure(text=str(int(v)))
                command(int(v))

            bar = ctk.CTkSlider(line, from_=low, to=high, number_of_steps=high - low, command=moved,
                                progress_color=theme.ACCENT, button_color=theme.TEXT,
                                button_hover_color=theme.ACCENT, fg_color=theme.BORDER)
            bar.pack(side="left", fill="x", expand=True)
            bar.set(self.config[key])
            note(hint)

        def button(text, hint, command):
            line = ctk.CTkFrame(box, fg_color="transparent")
            line.pack(fill="x", pady=4)
            theme.button(line, tr(text), command, width=170, height=32).pack(side="left", padx=(0, 12))
            theme.label(line, tr(hint), 12, theme.MUTED, wraplength=350).pack(side="left", fill="x", expand=True)

        section("Geral")
        line = row("Idioma do app")
        names = {"Português": "pt", "English": "en"}
        language = ctk.CTkSegmentedButton(line, values=list(names), font=theme.font(13), fg_color=theme.BORDER,
                                          command=lambda v: self.set_ui_language(names[v]),
                                          unselected_color=theme.BORDER, selected_color=theme.SELECTED,
                                          selected_hover_color=theme.SELECTED, text_color=theme.TEXT)
        language.pack(side="left")
        language.set("English" if i18n.language == "en" else "Português")
        line = row("Chave do ClientQuery")
        theme.entry(line, self.key, show="•", height=30, fg_color=theme.BG).pack(
            side="left", fill="x", expand=True)
        note("Liga os nomes de quem fala e o chat do TeamSpeak. Vale a partir do próximo Iniciar.")
        toggle("Modo leve (para PCs mais fracos)", "light_mode",
               "Pesa menos no PC e no jogo. A tradução fica mais simples e a legenda só aparece no fim da frase. "
               "Na primeira vez baixa modelos menores. Vale a partir do próximo Iniciar.")
        toggle("Ativar resposta rápida por atalho (Ctrl+Alt+T)", "popup",
               "Abre uma caixinha em cima do jogo para escrever e copiar a tradução.", self.apply_popup)
        toggle("Ao fechar no X, continuar em segundo plano", "tray",
               "O app fica perto do relógio e continua legendando.", self.apply_tray)

        section("Chat do TeamSpeak")
        toggle("Traduzir o chat do TeamSpeak (canal e privado)", "chat",
               "Mostra também a tradução do que as pessoas escrevem.")
        toggle("Chat do TeamSpeak só no histórico, sem legenda", "chat_history_only",
               "As mensagens vão para a aba Histórico e a legenda fica só para a voz.")

        section("Chat do jogo")
        toggle("Traduzir o chat do jogo", "game_chat",
               "Lê as mensagens na área marcada da tela. Deixe o chat aberto e a legenda fora dela.", self.apply_game_chat)
        toggle("Chat do jogo só no histórico, sem legenda", "game_history_only",
               "As mensagens vão para a aba Histórico e a legenda fica só para a voz.")
        button("Marcar área do chat", "Arraste o mouse em volta das mensagens do jogo.", self.select_area)

        section("Legenda")
        slider("Tamanho da letra", "font_size", "Aumente se estiver difícil de ler durante o jogo.", 11, 30,
               lambda v: self.set_look("font_size", v))
        slider("Legenda some após (s)", "fade_seconds", "Quantos segundos cada frase fica na tela.", 3, 30,
               lambda v: self.set("fade_seconds", v))
        line = row("Cor do fundo")
        self.swatch = ctk.CTkFrame(line, width=34, height=28, fg_color=self.config["background"],
                                   border_width=1, border_color=theme.MUTED, corner_radius=6)
        self.swatch.pack(side="left", padx=(0, 8))
        theme.button(line, tr("Escolher"), self.choose_background, height=28).pack(side="left", padx=(0, 8))
        theme.button(line, tr("Padrão"), lambda: self.set_background(DEFAULT_BACKGROUND), height=28).pack(side="left")
        note("Padrão volta para o fundo escuro original.")
        slider("Transparência geral (%)", "transparency", "Deixa a legenda inteira mais transparente, letra e fundo.",
               0, 80, lambda v: self.set_look("transparency", v))
        slider("Transparência do fundo (%)", "background_transparency",
               "Só o fundo. Em 100 fica apenas o texto.", 0, 100,
               lambda v: self.set_look("background_transparency", v))
        toggle("Legenda sempre acima de tudo", "above_all",
               "Fica por cima de todas as janelas e também da barra de tarefas.")
        button("Mover legenda", "Arraste a legenda para outro lugar. Clique de novo para fixar.",
               lambda: self.on_key("move"))

        section("Arquivos")
        button("Dicionário", "Corrija palavras que saem erradas. Uma por linha: errado=certo.",
               lambda: self.open(self.dictionary.path))
        button("Pasta do histórico", "Abre as conversas traduzidas, um arquivo por dia.",
               lambda: self.open(HOME / "historico"))

        section("Ajuda")
        button("Abrir assistente", "Refaz o passo a passo da primeira vez, com imagens.", self.open_wizard)
        button("Copiar registro de erro", "Copia os detalhes para pedir ajuda, sem a chave nem as conversas.",
               self.copy_log)
        button("Redefinir", "Volta os ajustes ao padrão. Mantém a chave, o histórico e o dicionário.",
               self.reset_settings)
        theme.label(box, tr("Atalhos: Ctrl+Alt+S iniciar/parar · R o que ele disse? · H esconder · M mover · T responder"),
                    12, theme.MUTED, wraplength=520).pack(fill="x", pady=(8, 0))

    # ---------- avisos ----------
    def _banner(self, text: str, color: str, action: str, command):
        banner = ctk.CTkFrame(self.banners, fg_color=theme.CARD, corner_radius=10, border_width=1, border_color=color)
        self.banners.pack(fill="x", before=self.cards)
        banner.pack(fill="x", pady=(6, 0))
        theme.button(banner, "✕", lambda: self.close_banner(banner), width=28, height=28).pack(side="right", padx=(0, 8), pady=6)
        theme.button(banner, action, command, height=28).pack(side="right", padx=8, pady=6)
        theme.label(banner, text, 13, wraplength=330).pack(side="left", padx=12, pady=6)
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

    def show_update(self, version: str, url: str) -> None:
        self.update_found = (version, url)
        self.update_banner = self._banner(tr("Versão {v} disponível", v=version), theme.ACCENT, tr("Baixar"),
                                          lambda: webbrowser.open(url))

    def update_status(self) -> None:
        color = theme.GREEN if self.listening else theme.RED
        self.dot.configure(text_color=color)
        self.status.configure(text=self.status_text[:80])
        if self.tray and getattr(self, "tray_color", None) != color:
            self.tray_color = color
            self.tray.set_color(color)

    def set_status(self, text: str) -> None:
        self.status_text = text
        self.update_status()

    def set_listening(self, on: bool) -> None:
        self.listening = on and self.running
        self.update_status()

    def set_names(self, text: str) -> None:
        self.names_text = text
        self.names_status.configure(text=text)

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
            self.overlay.apply_alpha()
            self.overlay.preview()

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
        self.status_text = tr("Ouvindo o TeamSpeak." if self.listening else "Parado.")
        self.names_text = ""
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
        self.overlay.preview()

    def reset_settings(self) -> None:
        if not messagebox.askyesno(tr("Redefinir"), tr("Voltar todos os ajustes ao padrão?\n\nA chave, o idioma "
                                   "do app, o histórico e o dicionário são mantidos."), parent=self.root):
            return
        self.config.reset()
        self.reply_language = self.config["language"]
        for ignored in self.people.values():
            ignored.set(False)
        if self.capture:
            self.capture.segmenter.set_speed(self.config["speed"])
        self.apply_popup()
        self.apply_tray()
        self.overlay.moving = self.overlay.hidden = False
        self.overlay.apply_alpha()
        self.overlay.preview()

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
        if self.hotkeys:
            self.hotkeys.set_enabled("reply", self.config["popup"])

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
        {"start": self.toggle, "repeat": self.overlay.repeat, "hide": self.overlay.toggle_hidden,
         "move": self.overlay.toggle_moving}[action]()

    def add_person(self, name: str) -> None:
        if name in self.people:
            return
        self.people[name] = tk.BooleanVar(value=name in self.config["ignored"])
        if self.people_frame is not None:
            self._person_row(name)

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

        def work():
            try:
                from .engine import Offline, Recognizer, Translator
                self.recognizer = self.recognizer or Recognizer()
                self.translator = self.translator or Translator(Offline(self.recognizer.gpu))
                self.post(self._loaded, None)
            except Exception as e:
                print(f"[modelos] {type(e).__name__}: {e}")
                self.post(self._loaded, e)

        threading.Thread(target=work, daemon=True).start()

    def _loaded(self, error) -> None:
        self.loading = False
        self.start_button.configure(state="normal")
        waiting, self.after_load = self.after_load, []
        if error:
            self.set_status(tr("Não consegui carregar os modelos: {e}", e=error))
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
        elif self.translator is None:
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

        def status(text):
            self.post(self.set_status, text)

        def failed(text):
            self.post(self.set_status, text)
            self.post(self.show_error)

        self.pipeline = Pipeline(self.config, self.speakers, self.dictionary, self.recognizer, self.translator,
                                 lambda c: self.post(self.show_caption, session, c), failed)
        self.capture = Capture(self.speakers, lambda n: n in self.config["ignored"], self.pipeline.push, status,
                               lambda level: self.post(self.set_level, level),
                               lambda on: self.post(self.set_listening, on), lambda: self.post(self.show_error))
        self.ts3 = TS3Query(self.config["api_key"], self.speakers,
                            lambda text: self.post(self.set_names, text),
                            lambda name: self.post(self.add_person, name),
                            lambda name, text: self.on_chat(session, name, text))
        self.capture.segmenter.set_speed(self.config["speed"])
        for thread in (self.pipeline, self.ts3, self.capture):
            thread.start()
        self.start_button.configure(text=tr("Parar"))
        self.apply_game_chat(False)
        if not self.recognizer.gpu:
            self.set_names(tr("Aviso: placa NVIDIA não encontrada, vai ficar lento."))

    def on_chat(self, session: int, name: str, text: str) -> None:
        """Chamado pela thread do TeamSpeak."""
        if session == self.session and self.running and self.config["chat"] and name not in self.config["ignored"]:
            self.pipeline.push_chat(name, text)

    # ---------- chat do jogo ----------
    def apply_game_chat(self, ask: bool = True) -> None:
        """Liga ou desliga a leitura conforme os Ajustes; sem área marcada, pede uma."""
        self._stop_game_chat()
        if not self.config["game_chat"]:
            return
        if not self.config["chat_region"]:
            if ask:
                self.select_area()
            return
        if not self.running:
            return
        session, pipeline = self.session, self.pipeline

        def message(name, text):
            if session == self.session and self.running:
                pipeline.push_game(name, text)

        def failed(error):
            self.post(self.set_names, tr("Não consegui ler o chat do jogo: {e}", e=error))
            self.post(self.show_error)

        self.game = GameChat(lambda: self.config["chat_region"], message, failed)
        self.game.start()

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
        self.root.deiconify()
        if region:
            self.set("chat_region", region)
            self.set("game_chat", True)
        elif not self.config["chat_region"]:
            self.set("game_chat", False)
        self.apply_game_chat(False)
        if self.tab == "Ajustes":
            self.show_tab("Ajustes")
        if region:
            self.notice.configure(text=tr("Área do chat marcada."), text_color=theme.GREEN)

    def stop(self) -> None:
        self.running = self.listening = False
        self._stop_game_chat()
        for thread in (self.capture, self.ts3, self.pipeline):
            thread.stop()
        self.speakers.clear()
        self.start_button.configure(text=tr("Iniciar"))
        self.set_status(tr("Parado."))
        self.set_level(0)

    def show_caption(self, session: int, caption) -> None:
        if not self.running or session != self.session:
            return
        if caption.chat:
            self.chats += 1
            key, shown = -1 - self.chats, caption.text
            if len(shown) > 160:
                shown = shown[:160].rstrip() + "…"
        else:
            key, shown = session * 100000 + caption.number, caption.text
        icon = "⚓" if caption.game else "✉" if caption.chat else ""
        only_history = caption.chat and self.config["game_history_only" if caption.game else "chat_history_only"]
        if not only_history:
            self.overlay.show(key, caption.name, shown, icon, GAME_COLOR if caption.game else None)
        if not caption.final:
            return
        if not caption.chat:
            self.set_status(tr("Ouvindo o TeamSpeak. Atraso: {delay} s", delay=f"{caption.delay:.1f}"))
        save_history(f"{icon} {caption.name}".strip(), caption.text)
        entry = (time.strftime("%H:%M"), caption.name, caption.text, icon)
        self.entries.append(entry)
        if self.history is not None:
            self.history.configure(state="normal")
            self._write(*entry)
            self.history.configure(state="disabled")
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
    scale = max(0.8, min(wanted, (root.winfo_screenheight() - 90) / 820))
    ctk.set_widget_scaling(scale)
    ctk.set_window_scaling(scale)
    return scale


def main() -> None:
    logs.setup()
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW(None, False, "RikeTranslator")
    if ctypes.get_last_error() == 183:
        i18n.set_language(Config()["ui_language"])
        ctypes.windll.user32.MessageBoxW(
            None, tr("O RikeTranslator já está aberto. Veja o ícone perto do relógio."), "RikeTranslator", 0x40)
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass
    ctk.deactivate_automatic_dpi_awareness()
    ctk.set_appearance_mode("dark")
    root = ctk.CTk()
    fit_to_screen(root)
    root.report_callback_exception = lambda kind, value, tb: sys.excepthook(kind, value, tb)
    app = App(root)
    from .hotkeys import Listener
    app.hotkeys = Listener(lambda action: app.post(app.on_key, action),
                           () if app.config["popup"] else ("reply",))
    app.hotkeys.start()
    update.check(__version__, lambda version, url: app.post(app.show_update, version, url))
    if not app.config["wizard_done"]:
        root.after(600, app.open_wizard)
    root.mainloop()
    os._exit(0)


if __name__ == "__main__":
    main()
