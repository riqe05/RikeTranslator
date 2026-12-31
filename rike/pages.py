"""Telas do menu: Pessoas, Legenda, Chat do jogo e Ajustes. Cada opção tem uma explicação curta."""
import tkinter as tk

import customtkinter as ctk

from . import i18n, theme
from .config import AUTO, DEFAULT, HOME, LANGUAGES
from .i18n import tr

DEFAULT_BACKGROUND = "#0c0d10"
WRAP = 580
MIN_ROWS = 9  # menos linhas que isso na área do chat é pouco
MOVERS = {"voice": "Mover legenda do TS3", "game": "Mover legenda do chat do jogo"}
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

    def __init__(self, app, parent, title: str, scroll: bool = True):
        self.app, self.parent = app, parent
        theme.label(parent, tr(title), 22, bold=True, height=32).pack(fill="x", pady=(0, 6))
        if scroll:
            self.scroll()

    def scroll(self) -> None:
        """Começa a parte que rola."""
        self.box = ctk.CTkScrollableFrame(self.parent, fg_color="transparent", height=80, scrollbar_button_color=theme.SELECTED,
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

    def choice(self, values: list, command, parent, height: int, size: int):
        return ctk.CTkSegmentedButton(parent, values=values, font=theme.font(size), fg_color=theme.CARD, height=height,
                                      command=command, unselected_color=theme.CARD,
                                      unselected_hover_color=theme.SELECTED, selected_color=theme.BORDER,
                                      selected_hover_color=theme.BORDER, text_color=theme.TEXT)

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
    from .sample import CaptionSample
    form = Form(app, parent, "Legenda", scroll=False)
    app.sample = CaptionSample(parent, app.config)
    line = ctk.CTkFrame(parent, fg_color="transparent")
    line.pack(fill="x", pady=(12, 2))
    for which, width in (("voice", 200), ("game", 260)):
        app.move_buttons[which] = theme.button(line, "", lambda w=which: app.move_caption(w), width=width, height=36)
        app.move_buttons[which].pack(side="left", padx=(0, 10))
    app.refresh_move_buttons()
    theme.label(parent, tr("Arraste no jogo; a roda do mouse muda a largura. Cada legenda guarda o seu lugar."), 13,
                theme.MUTED, height=18, wraplength=WRAP).pack(fill="x", pady=(2, 6))
    form.scroll()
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


def game(app, parent) -> None:
    form = Form(app, parent, "Chat do jogo")
    form.toggle("Traduzir o chat do jogo", "game_chat",
                "Lê as mensagens na área marcada da tela, em inglês, espanhol e turco. "
                "Deixe o chat aberto e a legenda fora dessa área.", app.apply_game_chat)
    form.button("Marcar área do chat", "Marque o chat inteiro, começando antes do número. Quanto mais alta a área, "
                "menos mensagens se perdem.", app.select_area)
    if app.area_report:
        area_report(app, form)
    form.toggle("Mostrar os nicks iguais aos do jogo", "nick_pictures",
                "Usa o nick recortado da tela, com símbolos e emojis. Desligado, mostra em letras comuns.")
    form.section("Onde mostrar a tradução")
    names = {tr(label): place for place, (label, _hint) in PLACES.items()}
    place = app.config["game_place"] if app.config["game_place"] in PLACES else "junto"
    choice = form.choice(list(names), lambda v: app.set_game_place(names[v]), form.box, 36, 14)
    choice.pack(anchor="w", pady=(4, 6))
    choice.set(tr(PLACES[place][0]))
    form.note(PLACES[place][1])
    if place == "separado":
        line = ctk.CTkFrame(form.box, fg_color="transparent")
        line.pack(fill="x", pady=5)
        app.move_buttons["game"] = theme.button(line, "", lambda: app.move_caption("game"), width=260, height=36)
        app.move_buttons["game"].pack(side="left", padx=(0, 14))
        app.refresh_move_buttons()


def area_findings(report: dict) -> list:
    """[(texto, está bom?)] sobre a área marcada."""
    if report.get("busy"):
        return [(tr("Conferindo a área…"), True)]
    if report.get("failed"):
        return [(tr("Não consegui conferir a área. Tente marcar de novo."), False)]
    count, found = len(report["messages"]) if report.get("numbered") else 0, []
    if not count:
        return [(tr("Não achei mensagens aqui. Deixe o chat do jogo aberto e sem janelas por cima, e marque de novo."),
                 False)]
    found.append((tr("Li 1 mensagem.") if count == 1 else tr("Li {n} mensagens.", n=count), True))
    if report["left"]:
        found.append((tr("Está cortando o começo das linhas. Comece mais à esquerda, antes do número."), False))
    if report["right"]:
        found.append((tr("Está cortando o fim das linhas. Vá mais para a direita."), False))
    if report["rows"] and report["rows"] < MIN_ROWS:
        found.append((tr("Cabem só umas {n} linhas. Com o chat rápido, algumas passam sem ser lidas. Se der, marque uma "
                         "área mais alta.", n=report["rows"]), False))
    if len(found) == 1:
        found.append((tr("A área está boa."), True))
    return found


def area_report(app, form) -> None:
    card = ctk.CTkFrame(form.box, fg_color=theme.CARD, corner_radius=10)
    card.pack(fill="x", pady=(4, 12), padx=(0, 6))
    for number, (text, good) in enumerate(area_findings(app.area_report)):
        theme.label(card, ("✓  " if good else "!  ") + text, 13, theme.GREEN if good else theme.ACCENT, height=18,
                    wraplength=WRAP - 30).pack(fill="x", padx=14, pady=(10 if number == 0 else 2, 2))
    for name, text in app.area_report.get("messages", [])[-3:]:
        shown = f"{name}: {text}" if name else text
        theme.label(card, shown if len(shown) <= 76 else shown[:75].rstrip() + "…", 12, theme.MUTED, height=16).pack(
            fill="x", padx=14)
    again = theme.button(card, tr("Conferir de novo"), app.check_area, width=150, height=30)
    again.pack(anchor="w", padx=14, pady=(8, 12))
    if app.area_report.get("busy"):
        again.configure(state="disabled")


def settings(app, parent) -> None:
    """Ajustes em abas. A aba escolhida continua a mesma ao voltar."""
    form = Form(app, parent, "Ajustes", scroll=False)
    bar = ctk.CTkFrame(parent, fg_color="transparent")
    bar.pack(fill="x", pady=(0, 8))
    for name in GROUPS:
        chosen = name == app.settings_tab
        cell = ctk.CTkFrame(bar, fg_color="transparent")
        cell.pack(side="left", padx=(0, 10))
        ctk.CTkButton(cell, text=tr(name), width=20, height=28, corner_radius=8, fg_color="transparent",
                      hover_color=theme.SELECTED, text_color=theme.TEXT if chosen else theme.MUTED,
                      font=theme.font(15, chosen), command=lambda n=name: app.show_settings(n)).pack()
        ctk.CTkFrame(cell, height=3, width=30, corner_radius=2, fg_color=theme.ACCENT if chosen else theme.BG).pack(
            fill="x", padx=8, pady=(2, 0))
    form.scroll()
    GROUPS[app.settings_tab](app, form)


def general(app, form) -> None:
    form.toggle("Modo leve (para PCs mais fracos)", "light_mode",
                "Pesa menos no PC e no jogo. A tradução fica mais simples e a legenda só aparece no fim da frase. "
                "Na primeira vez baixa modelos menores. Vale a partir do próximo Iniciar.")
    line = form.row("Idioma do app")
    names = {"Português": "pt", "English": "en"}
    language = form.choice(list(names), lambda v: app.set_ui_language(names[v]), line, 32, 13)
    language.pack(side="left")
    language.set("English" if i18n.language == "en" else "Português")
    form.note("Em inglês, as legendas também saem em inglês.")
    line = form.row("Chave do ClientQuery")
    theme.entry(line, app.key, show="•", height=34).pack(side="left", fill="x", expand=True, padx=(0, 6))
    form.note("Liga os nomes de quem fala e o chat do TeamSpeak. Vale a partir do próximo Iniciar.")
    form.toggle("Iniciar e parar junto com o TeamSpeak", "auto_start",
                "A legenda liga sozinha quando o TeamSpeak abre e para quando ele fecha. O app precisa estar aberto.")
    form.toggle("Ao fechar no X, continuar em segundo plano", "tray",
                "O app fica perto do relógio e continua legendando.", app.apply_tray)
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


def shortcuts(app, form) -> None:
    form.note("Clique num atalho e aperte as teclas novas, com Ctrl ou Alt. Esc cancela e Backspace deixa sem atalho.")
    for action in KEYS:
        form.key(action)
    app.refresh_keys()
    form.section("Responder")
    form.toggle("Resposta rápida por atalho", "popup",
                "Abre uma caixinha em cima do jogo para escrever e copiar a tradução.", app.apply_popup)


def chats(app, form) -> None:
    form.toggle("Usar o Google nos chats", "chat_google",
                "Entende bem melhor gírias e abreviações. O texto dos chats do jogo e do TeamSpeak é enviado ao Google; "
                "a voz continua no tradutor escolhido em Ao vivo.")
    form.section("Chat do TeamSpeak")
    form.toggle("Traduzir o chat do TeamSpeak (canal, privado e poke)", "chat",
                "Mostra também a tradução do que as pessoas escrevem. O poke aparece em destaque.")
    form.toggle("Traduzir também o chat geral do servidor", "chat_general",
                "Só o que as pessoas escrevem, com [Geral] antes do nome. Desligue se vier mensagem demais.")
    form.toggle("Só no histórico, sem legenda", "chat_history_only",
                "As mensagens aparecem só em Ao vivo, e a legenda fica livre para a voz.")
    form.section("Chat do jogo")
    form.button("Abrir Chat do jogo", "A área da tela, os nicks e o lugar da legenda ficam na tela Chat do jogo.",
                lambda: app.show_tab("Chat do jogo"))


def support(app, form) -> None:
    form.button("Abrir assistente", "Refaz o passo a passo da primeira vez, com imagens.", app.open_wizard)
    form.button("Copiar registro de erro", "Copia os detalhes para pedir ajuda, sem a chave nem as conversas.",
                app.copy_log)
    form.button("Redefinir", "Volta os ajustes ao padrão. Mantém a chave, o histórico, o dicionário e as correções.",
                app.reset_settings)
    form.section("Arquivos")
    form.button("Dicionário", "Corrija palavras que saem erradas. Uma por linha: errado=certo.",
                lambda: app.open(app.dictionary.path))
    form.button("Pasta do histórico", "Abre as conversas traduzidas, um arquivo por dia.",
                lambda: app.open(HOME / "historico"))


GROUPS = {"Geral": general, "Atalhos": shortcuts, "Chat": chats, "Ajuda": support}
PAGES = {"Pessoas": people, "Legenda": captions, "Chat do jogo": game, "Ajustes": settings}
