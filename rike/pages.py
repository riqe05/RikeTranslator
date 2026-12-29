"""Telas do menu: Pessoas, Legenda, Chat do jogo e Ajustes. Cada opção tem uma explicação curta."""
import tkinter as tk

import customtkinter as ctk

from . import i18n, theme
from .config import AUTO, DEFAULT, HOME, LANGUAGES
from .i18n import tr

DEFAULT_BACKGROUND = "#0c0d10"
WRAP = 580
KEYS = {"start": "Iniciar ou parar", "repeat": "O que ele disse?", "hide": "Esconder a legenda",
        "move": "Mover a legenda", "reply": "Responder"}
PLACES = {
    "junto": ("Junto com a voz", "As mensagens do jogo entram na mesma legenda das falas."),
    "separado": ("Em outro lugar", "O chat do jogo ganha uma legenda só dele. Letra, cor e transparência são as "
                                   "mesmas da tela Legenda."),
    "historico": ("Só no histórico", "As mensagens aparecem só em Ao vivo, e a legenda fica livre para a voz."),
}


class Form:
    """Peças repetidas das telas de opções."""

    def __init__(self, app, parent, title: str):
        self.app = app
        theme.label(parent, tr(title), 22, bold=True, height=32).pack(fill="x", pady=(0, 6))
        self.box = ctk.CTkScrollableFrame(parent, fg_color="transparent", height=80, scrollbar_button_color=theme.SELECTED,
                                          scrollbar_button_hover_color=theme.BORDER)
        self.box.pack(fill="both", expand=True)

    def section(self, title: str) -> None:
        theme.label(self.box, tr(title), 15, theme.ACCENT, bold=True).pack(fill="x", pady=(16, 4))

    def note(self, text: str, indent=0) -> None:
        theme.label(self.box, tr(text), 13, theme.MUTED, wraplength=WRAP - indent, height=18).pack(
            fill="x", padx=(indent, 0), pady=(0, 10))

    def toggle(self, text: str, key: str, hint: str, after=None) -> None:
        variable = tk.BooleanVar(value=self.app.config[key])

        def changed():
            self.app.set(key, variable.get())
            if after:
                after()

        theme.switch(self.box, tr(text), variable, changed).pack(anchor="w", pady=(4, 0))
        self.note(hint, 45)

    def row(self, text: str):
        line = ctk.CTkFrame(self.box, fg_color="transparent")
        line.pack(fill="x", pady=(3, 1))
        theme.label(line, tr(text), 14, width=210).pack(side="left")
        return line

    def slider(self, text: str, key: str, hint: str, low: int, high: int, command) -> None:
        line = self.row(text)
        value = theme.label(line, str(self.app.config[key]), 14, theme.SOFT, width=34)
        value.pack(side="right", padx=(8, 4))

        def moved(v):
            value.configure(text=str(int(v)))
            command(int(v))

        bar = ctk.CTkSlider(line, from_=low, to=high, number_of_steps=high - low, command=moved,
                            progress_color=theme.ACCENT, button_color=theme.TEXT,
                            button_hover_color=theme.ACCENT, fg_color=theme.BORDER)
        bar.pack(side="left", fill="x", expand=True)
        bar.set(self.app.config[key])
        self.note(hint)

    def key(self, action: str) -> None:
        line = self.row(KEYS[action])
        button = theme.button(line, "", lambda: self.app.capture_key(action), width=170, height=32)
        button.pack(side="left", padx=(0, 12))
        note = theme.label(line, "", 13, theme.RED, height=18)
        note.pack(side="left")
        self.app.key_rows[action] = button, note

    def button(self, text: str, hint: str, command) -> None:
        line = ctk.CTkFrame(self.box, fg_color="transparent")
        line.pack(fill="x", pady=5)
        theme.button(line, tr(text), command, width=190, height=36).pack(side="left", padx=(0, 14))
        theme.label(line, tr(hint), 13, theme.MUTED, wraplength=WRAP - 210).pack(side="left", fill="x", expand=True)


def people(app, parent) -> None:
    form = Form(app, parent, "Pessoas")
    form.note("As pessoas aparecem aqui quando os nomes estiverem ligados. Escolha o idioma de cada uma; "
              "Padrão usa o de \"Ouvir em\". Ligue \"ignorar\" para não legendar alguém.")
    app.people_frame = form.box
    for name in app.people:
        person(app, name)


def person(app, name: str) -> None:
    row = ctk.CTkFrame(app.people_frame, fg_color=theme.CARD, corner_radius=10)
    row.pack(fill="x", pady=3)
    # os controles primeiro: um nome comprido não os empurra para fora
    theme.switch(row, tr("ignorar"), app.people[name], app._save_ignored).pack(side="right", padx=(0, 6), pady=9)
    menu = theme.menu(row, [DEFAULT, AUTO, *LANGUAGES], app.config["people_languages"].get(name, DEFAULT),
                      lambda language: app.set_person_language(name, language), width=136, color=theme.SELECTED)
    menu.pack(side="right", padx=14)
    theme.label(row, name, 14, app.config.color_for(name), bold=True).pack(side="left", fill="x", expand=True, padx=(14, 0))


def captions(app, parent) -> None:
    form = Form(app, parent, "Legenda")
    form.slider("Tamanho da letra", "font_size", "Aumente se estiver difícil de ler durante o jogo.", 11, 30,
                lambda v: app.set_look("font_size", v))
    form.slider("Legenda some após (s)", "fade_seconds", "Quantos segundos cada frase fica na tela.", 3, 30,
                lambda v: app.set("fade_seconds", v))
    line = form.row("Cor do fundo")
    app.swatch = ctk.CTkFrame(line, width=36, height=32, fg_color=app.config["background"],
                              border_width=1, border_color=theme.MUTED, corner_radius=8)
    app.swatch.pack(side="left", padx=(0, 8))
    theme.button(line, tr("Escolher"), app.choose_background, height=32).pack(side="left", padx=(0, 8))
    theme.button(line, tr("Padrão"), lambda: app.set_background(DEFAULT_BACKGROUND), height=32).pack(side="left")
    form.note("Padrão volta para o fundo escuro original.")
    form.slider("Transparência geral (%)", "transparency", "Deixa a legenda inteira mais transparente, letra e fundo.",
                0, 80, lambda v: app.set_look("transparency", v))
    form.slider("Transparência do fundo (%)", "background_transparency", "Só o fundo. Em 100 fica apenas o texto.",
                0, 100, lambda v: app.set_look("background_transparency", v))
    form.toggle("Legenda sempre acima de tudo", "above_all",
                "Fica por cima de todas as janelas e também da barra de tarefas.")
    form.button("Mover legenda", "Arraste a legenda para outro lugar. Clique de novo para fixar.",
                lambda: app.on_key("move"))


def game(app, parent) -> None:
    form = Form(app, parent, "Chat do jogo")
    form.toggle("Traduzir o chat do jogo", "game_chat",
                "Lê as mensagens na área marcada da tela, em inglês, espanhol e turco. "
                "Deixe o chat aberto e a legenda fora dessa área.", app.apply_game_chat)
    form.button("Marcar área do chat", "Arraste o mouse em volta das mensagens do jogo.", app.select_area)
    form.toggle("Mostrar os nicks iguais aos do jogo", "nick_pictures",
                "Usa o nick recortado da tela, com símbolos e emojis. Desligado, mostra em letras comuns.")
    form.section("Onde mostrar a tradução")
    names = {tr(label): place for place, (label, _hint) in PLACES.items()}
    place = app.config["game_place"] if app.config["game_place"] in PLACES else "junto"
    choice = ctk.CTkSegmentedButton(form.box, values=list(names), font=theme.font(14), fg_color=theme.CARD, height=36,
                                    command=lambda v: app.set_game_place(names[v]),
                                    unselected_color=theme.CARD, unselected_hover_color=theme.SELECTED,
                                    selected_color=theme.BORDER, selected_hover_color=theme.BORDER,
                                    text_color=theme.TEXT)
    choice.pack(anchor="w", pady=(4, 6))
    choice.set(tr(PLACES[place][0]))
    form.note(PLACES[place][1])
    if place == "separado":
        form.button("Mover legenda do chat", "Arraste para outro lugar; a roda do mouse muda a largura. "
                    "Clique de novo para fixar.", app.move_game_caption)


def settings(app, parent) -> None:
    form = Form(app, parent, "Ajustes")
    form.toggle("Modo leve (para PCs mais fracos)", "light_mode",
                "Pesa menos no PC e no jogo. A tradução fica mais simples e a legenda só aparece no fim da frase. "
                "Na primeira vez baixa modelos menores. Vale a partir do próximo Iniciar.")
    line = form.row("Idioma do app")
    names = {"Português": "pt", "English": "en"}
    language = ctk.CTkSegmentedButton(line, values=list(names), font=theme.font(13), fg_color=theme.CARD, height=32,
                                      command=lambda v: app.set_ui_language(names[v]),
                                      unselected_color=theme.CARD, unselected_hover_color=theme.SELECTED,
                                      selected_color=theme.BORDER, selected_hover_color=theme.BORDER,
                                      text_color=theme.TEXT)
    language.pack(side="left")
    language.set("English" if i18n.language == "en" else "Português")
    form.note("Em inglês, as legendas também saem em inglês.")
    line = form.row("Chave do ClientQuery")
    theme.entry(line, app.key, show="•", height=34).pack(side="left", fill="x", expand=True, padx=(0, 6))
    form.note("Liga os nomes de quem fala e o chat do TeamSpeak. Vale a partir do próximo Iniciar.")
    form.toggle("Iniciar e parar junto com o TeamSpeak", "auto_start",
                "A legenda liga sozinha quando o TeamSpeak abre e para quando ele fecha. O app precisa estar aberto.")
    form.toggle("Resposta rápida por atalho", "popup",
                "Abre uma caixinha em cima do jogo para escrever e copiar a tradução.", app.apply_popup)
    form.toggle("Ao fechar no X, continuar em segundo plano", "tray",
                "O app fica perto do relógio e continua legendando.", app.apply_tray)

    form.section("Atalhos")
    form.note("Clique num atalho e aperte as teclas novas, com Ctrl ou Alt. Esc cancela e Backspace deixa sem atalho.")
    for action in KEYS:
        form.key(action)
    app.refresh_keys()

    form.section("Destaques")
    form.toggle("Destacar frases com estas palavras", "mark",
                "A frase aparece em laranja, na legenda e em Ao vivo.")
    line = form.row("Seu nick e palavras")
    words = theme.entry(line, height=34, placeholder_text=tr("Exemplo: Rike, ajuda, ilha"))
    words.pack(side="left", fill="x", expand=True, padx=(0, 6))
    if app.config["mark_words"]:
        words.insert(0, app.config["mark_words"])
    words.bind("<KeyRelease>", lambda _e: app.set("mark_words", words.get().strip()))
    form.note("Separe por vírgula. Vale para a tradução e para a frase original.")

    form.section("Chat do TeamSpeak")
    form.toggle("Traduzir o chat do TeamSpeak (canal e privado)", "chat",
                "Mostra também a tradução do que as pessoas escrevem.")
    form.toggle("Traduzir também o chat geral do servidor", "chat_general",
                "Só o que as pessoas escrevem, com [Geral] antes do nome. Desligue se vier mensagem demais.")
    form.toggle("Só no histórico, sem legenda", "chat_history_only",
                "As mensagens aparecem só em Ao vivo, e a legenda fica livre para a voz.")

    form.section("Arquivos")
    form.button("Dicionário", "Corrija palavras que saem erradas. Uma por linha: errado=certo.",
                lambda: app.open(app.dictionary.path))
    form.button("Pasta do histórico", "Abre as conversas traduzidas, um arquivo por dia.",
                lambda: app.open(HOME / "historico"))

    form.section("Ajuda")
    form.button("Abrir assistente", "Refaz o passo a passo da primeira vez, com imagens.", app.open_wizard)
    form.button("Copiar registro de erro", "Copia os detalhes para pedir ajuda, sem a chave nem as conversas.",
                app.copy_log)
    form.button("Redefinir", "Volta os ajustes ao padrão. Mantém a chave, o histórico, o dicionário e as correções.",
                app.reset_settings)


PAGES = {"Pessoas": people, "Legenda": captions, "Chat do jogo": game, "Ajustes": settings}
