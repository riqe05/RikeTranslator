"""Janela principal do Rike Translator."""
import ctypes
import os
import queue
import sys
import threading
import tkinter as tk
from tkinter import colorchooser, ttk

from . import __version__
from .audio import Capture, Segmenter
from .config import AUTO, HOME, LANGUAGES, Config, Dictionary, save_history
from .overlay import Overlay
from .ts3 import Speakers, TS3Query

BG, PANEL, TEXT, MUTED, ACCENT = "#0f1115", "#181b21", "#e8eaed", "#8a919c", "#5ec8ff"
ENGINES = {"No meu PC (sem limite)": "offline", "Google (PC de reserva)": "google"}


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.config, self.dictionary, self.speakers = Config(), Dictionary(), Speakers()
        self.inbox: queue.SimpleQueue = queue.SimpleQueue()
        self.recognizer = self.translator = self.pipeline = self.capture = self.ts3 = None
        self.running = self.loading = False
        self.people: dict = {}
        self.written: set = set()
        self.session = 0
        root.title(f"Rike Translator {__version__}")
        root.geometry("640x790")
        root.minsize(560, 740)
        root.configure(bg=BG)
        self._style()
        self._build()
        self.overlay = Overlay(root, self.config)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self._drain()

    # ---------- visual ----------
    def _style(self) -> None:
        s = ttk.Style(self.root)
        s.theme_use("clam")
        s.configure(".", background=BG, foreground=TEXT, fieldbackground=PANEL, bordercolor=PANEL,
                    lightcolor=PANEL, darkcolor=PANEL, troughcolor=PANEL, font=("Segoe UI", 10))
        s.configure("TButton", background=PANEL, padding=(14, 8), borderwidth=0)
        s.map("TButton", background=[("active", "#252a33")])
        s.configure("Start.TButton", background=ACCENT, foreground="#08131a", font=("Segoe UI", 11, "bold"))
        s.map("Start.TButton", background=[("active", "#8ad8ff"), ("disabled", PANEL)])
        s.configure("TNotebook", borderwidth=0, bordercolor=BG, lightcolor=BG, darkcolor=BG)
        s.configure("TNotebook.Tab", background=BG, foreground=MUTED, padding=(14, 6), borderwidth=0)
        s.map("TNotebook.Tab", background=[("selected", PANEL)], foreground=[("selected", TEXT)])
        s.configure("TCombobox", arrowcolor=TEXT, background=PANEL)
        s.map("TCombobox", fieldbackground=[("readonly", PANEL)], foreground=[("readonly", TEXT)])
        s.configure("TCheckbutton", background=PANEL)
        s.map("TCheckbutton", background=[("active", PANEL)])
        self.root.option_add("*TCombobox*Listbox.background", PANEL)
        self.root.option_add("*TCombobox*Listbox.foreground", TEXT)

    def _label(self, parent, text="", color=TEXT, size=10, bg=BG, **kw):
        return tk.Label(parent, text=text, fg=color, bg=bg, font=("Segoe UI", size), anchor="w", justify="left", **kw)

    def _entry(self, parent, variable, **kw):
        return tk.Entry(parent, textvariable=variable, bg=PANEL, fg=TEXT, insertbackground=TEXT, relief="flat",
                        highlightthickness=0, font=("Segoe UI", 11), **kw)

    def _build(self) -> None:
        top = tk.Frame(self.root, bg=BG)
        top.pack(fill="x", padx=18, pady=(16, 8))
        self._label(top, "Rike Translator", size=18).pack(side="left")
        self._label(top, f"v{__version__}", MUTED, 9).pack(side="left", padx=8, pady=(8, 0))
        self.start_button = ttk.Button(top, text="Iniciar", style="Start.TButton", command=self.toggle)
        self.start_button.pack(side="right")

        row = tk.Frame(self.root, bg=BG)
        row.pack(fill="x", padx=18)
        self._label(row, "Ouvir em", MUTED).pack(side="left")
        self.language = tk.StringVar(value=self.config["language"])
        box = ttk.Combobox(row, textvariable=self.language, values=[*LANGUAGES, AUTO], state="readonly", width=13)
        box.pack(side="left", padx=(8, 18))
        box.bind("<<ComboboxSelected>>", lambda _e: self.set("language", self.language.get()))
        self._label(row, "Tradução", MUTED).pack(side="left")
        current = next((k for k, v in ENGINES.items() if v == self.config["engine"]), next(iter(ENGINES)))
        self.engine = tk.StringVar(value=current)
        box = ttk.Combobox(row, textvariable=self.engine, values=list(ENGINES), state="readonly", width=23)
        box.pack(side="left", padx=8)
        box.bind("<<ComboboxSelected>>", lambda _e: self.set("engine", ENGINES[self.engine.get()]))

        row = tk.Frame(self.root, bg=BG)
        row.pack(fill="x", padx=18, pady=(8, 0))
        self._label(row, "Velocidade da legenda", MUTED).pack(side="left")
        self.speed = tk.StringVar(value=self.config["speed"])
        box = ttk.Combobox(row, textvariable=self.speed, values=list(Segmenter.SPEEDS), state="readonly", width=13)
        box.pack(side="left", padx=8)
        box.bind("<<ComboboxSelected>>", lambda _e: self.set_speed())

        self.status = self._label(self.root, "Pronto.", MUTED, wraplength=590)
        self.status.pack(fill="x", padx=18, pady=(10, 0))
        self.names_status = self._label(self.root, "", MUTED, 9, wraplength=590)
        self.names_status.pack(fill="x", padx=18)
        self.meter = tk.Canvas(self.root, height=4, bg=PANEL, highlightthickness=0)
        self.meter.pack(fill="x", padx=18, pady=8)

        reply = tk.Frame(self.root, bg=BG)
        reply.pack(side="bottom", fill="x", padx=18, pady=(8, 14))
        self.reply_label = self._label(reply, "Responder: escreva em português e tecle Enter", MUTED, 9)
        self.reply_label.pack(fill="x")
        line = tk.Frame(reply, bg=BG)
        line.pack(fill="x", pady=(4, 0))
        self.reply_language = tk.StringVar(value=self.config["language"] if self.config["language"] in LANGUAGES else "Turco")
        ttk.Combobox(line, textvariable=self.reply_language, values=list(LANGUAGES), state="readonly",
                     width=11).pack(side="right", padx=(8, 0))
        self.reply = tk.StringVar()
        entry = self._entry(line, self.reply)
        entry.pack(side="left", fill="x", expand=True, ipady=6)
        entry.bind("<Return>", lambda _e: self.send_reply())

        tabs = ttk.Notebook(self.root)
        tabs.pack(fill="both", expand=True, padx=18)
        history, people, settings = (tk.Frame(tabs, bg=PANEL) for _ in range(3))
        for frame, title in ((history, "Histórico"), (people, "Pessoas"), (settings, "Ajustes")):
            tabs.add(frame, text=title)
        self.history = tk.Text(history, bg=PANEL, fg=TEXT, relief="flat", wrap="word", font=("Segoe UI", 10),
                               padx=12, pady=8, state="disabled", height=8)
        self.history.pack(fill="both", expand=True)
        self.people_frame = tk.Frame(people, bg=PANEL)
        self.people_frame.pack(fill="both", expand=True, padx=12, pady=8)
        self._label(self.people_frame, "As pessoas aparecem aqui quando os nomes estiverem ligados.\n"
                    "Marque quem você NÃO quer legendar.", MUTED, 9, PANEL).pack(fill="x", pady=(0, 6))
        self._settings(settings)

    def _settings(self, frame) -> None:
        box = tk.Frame(frame, bg=PANEL)
        box.pack(fill="both", expand=True, padx=12, pady=10)
        self._label(box, "Chave do ClientQuery (TeamSpeak > Ferramentas > Opções > Complementos >\n"
                    "ClientQuery > Configurações). Vale a partir do próximo Iniciar.", MUTED, 9, PANEL).pack(fill="x")
        self.key = tk.StringVar(value=self.config["api_key"])
        tk.Entry(box, textvariable=self.key, show="•", bg=BG, fg=TEXT, insertbackground=TEXT,
                 relief="flat", highlightthickness=0).pack(fill="x", ipady=5, pady=(4, 10))
        self.key.trace_add("write", lambda *_: self.set("api_key", self.key.get().strip()))
        for text, key, low, high in (("Tamanho da letra", "font_size", 11, 30), ("Legenda some após (s)", "fade_seconds", 3, 30)):
            row = tk.Frame(box, bg=PANEL)
            row.pack(fill="x", pady=3)
            self._label(row, text, bg=PANEL, width=22).pack(side="left")
            scale = tk.Scale(row, from_=low, to=high, orient="horizontal", bg=PANEL, fg=TEXT, troughcolor=BG,
                             highlightthickness=0, length=220, command=lambda v, k=key: self.set(k, int(v)))
            scale.set(self.config[key])
            scale.pack(side="left")
        row = tk.Frame(box, bg=PANEL)
        row.pack(fill="x", pady=(8, 0))
        self._label(row, "Cor do fundo da legenda", bg=PANEL, width=22).pack(side="left")
        self.swatch = tk.Frame(row, bg=self.config["background"], width=34, height=22,
                               highlightthickness=1, highlightbackground=MUTED)
        self.swatch.pack(side="left", padx=(0, 8))
        ttk.Button(row, text="Escolher", command=self.choose_background).pack(side="left", padx=(0, 8))
        ttk.Button(row, text="Padrão", command=lambda: self.set_background("#0c0d10")).pack(side="left")
        row = tk.Frame(box, bg=PANEL)
        row.pack(fill="x", pady=3)
        self._label(row, "Transparência geral (%)", bg=PANEL, width=22).pack(side="left")
        scale = tk.Scale(row, from_=0, to=80, orient="horizontal", bg=PANEL, fg=TEXT, troughcolor=BG,
                         highlightthickness=0, length=220, command=lambda v: self.set_transparency(int(v)))
        scale.set(self.config["transparency"])
        scale.pack(side="left")
        row = tk.Frame(box, bg=PANEL)
        row.pack(fill="x", pady=3)
        self._label(row, "Transparência do fundo (%)", bg=PANEL, width=22).pack(side="left")
        scale = tk.Scale(row, from_=0, to=100, orient="horizontal", bg=PANEL, fg=TEXT, troughcolor=BG,
                         highlightthickness=0, length=220,
                         command=lambda v: self.set_transparency(int(v), "background_transparency"))
        scale.set(self.config["background_transparency"])
        scale.pack(side="left")
        self.above_all = tk.BooleanVar(value=self.config["above_all"])
        ttk.Checkbutton(box, text="Legenda sempre acima de tudo, inclusive da barra de tarefas", variable=self.above_all,
                        command=lambda: self.set("above_all", self.above_all.get())).pack(anchor="w", pady=(8, 0))
        row = tk.Frame(box, bg=PANEL)
        row.pack(fill="x", pady=(10, 6))
        for text, command in (("Mover legenda", lambda: self.on_key("move")), ("Dicionário", lambda: self.open(self.dictionary.path)),
                              ("Pasta do histórico", lambda: self.open(HOME / "historico"))):
            ttk.Button(row, text=text, command=command).pack(side="left", padx=(0, 8))
        self._label(box, "Ctrl+Alt+S iniciar/parar · Ctrl+Alt+R o que ele disse? · Ctrl+Alt+H esconder · Ctrl+Alt+M mover",
                    MUTED, 9, PANEL).pack(fill="x")

    # ---------- ações ----------
    def set(self, key, value) -> None:
        if self.config[key] != value:
            self.config[key] = value
            self.config.save()

    def set_speed(self) -> None:
        self.set("speed", self.speed.get())
        if self.capture:
            self.capture.segmenter.set_speed(self.config["speed"])

    def choose_background(self) -> None:
        color = colorchooser.askcolor(self.config["background"], title="Cor do fundo da legenda", parent=self.root)[1]
        if color:
            self.set_background(color)

    def set_background(self, color: str) -> None:
        self.set("background", color)
        self.swatch.configure(bg=color)
        self.overlay.preview()

    def set_transparency(self, value: int, option: str = "transparency") -> None:
        if value == self.config[option]:
            return  # o controle também chama isto ao ser criado
        self.set(option, value)
        self.overlay.apply_alpha()
        self.overlay.preview()

    def open(self, path) -> None:
        if not path.suffix:
            path.mkdir(parents=True, exist_ok=True)
        os.startfile(path)

    def post(self, fn, *args) -> None:
        """Único jeito de outra thread mexer na janela."""
        self.inbox.put((fn, args))

    def _drain(self) -> None:
        while not self.inbox.empty():
            fn, args = self.inbox.get()
            try:
                fn(*args)
            except Exception as e:
                print(f"[janela] {type(e).__name__}: {e}")
        self.root.after(30, self._drain)

    def on_key(self, action: str) -> None:
        {"start": self.toggle, "repeat": self.overlay.repeat, "hide": self.overlay.toggle_hidden,
         "move": self.overlay.toggle_moving}[action]()

    def set_status(self, text: str) -> None:
        self.status.configure(text=text)

    def set_level(self, level: float) -> None:
        self.meter.delete("all")
        self.meter.create_rectangle(0, 0, self.meter.winfo_width() * min(1, level * 3), 4, fill=ACCENT, width=0)

    def add_person(self, name: str) -> None:
        if name in self.people:
            return
        ignored = self.people[name] = tk.BooleanVar(value=name in self.config["ignored"])
        row = tk.Frame(self.people_frame, bg=PANEL)
        row.pack(fill="x")
        self._label(row, name, self.config.color_for(name), 10, PANEL).pack(side="left")
        ttk.Checkbutton(row, text="ignorar", variable=ignored, command=self._save_ignored).pack(side="right")

    def _save_ignored(self) -> None:
        unseen = [n for n in self.config["ignored"] if n not in self.people]
        self.set("ignored", unseen + [n for n, v in self.people.items() if v.get()])

    def load_models(self, then) -> None:
        if self.loading:
            return
        self.loading = True
        self.start_button.configure(state="disabled")
        self.set_status("Carregando os modelos. Na primeira vez são alguns GB de download...")

        def work():
            try:
                from .engine import Offline, Recognizer, Translator
                self.recognizer = self.recognizer or Recognizer()
                self.translator = self.translator or Translator(Offline(self.recognizer.gpu))
                self.post(then)
            except Exception as e:
                print(f"[modelos] {type(e).__name__}: {e}")
                self.post(self.set_status, f"Não consegui carregar os modelos: {e}")
            self.post(self._loaded)

        threading.Thread(target=work, daemon=True).start()

    def _loaded(self) -> None:
        self.loading = False
        self.start_button.configure(state="normal")

    def toggle(self) -> None:
        if str(self.start_button["state"]) == "disabled":
            return
        if self.running:
            self.stop()
        elif self.translator is None:
            self.load_models(self.start)
        else:
            self.start()

    def start(self) -> None:
        from .pipeline import Pipeline
        self.running = True
        self.session += 1
        session = self.session
        self.overlay.captions.clear()
        status = lambda text: self.post(self.set_status, text)
        self.pipeline = Pipeline(self.config, self.speakers, self.dictionary, self.recognizer, self.translator,
                                 lambda c: self.post(self.show_caption, session, c), status)
        self.capture = Capture(self.speakers, lambda n: n in self.config["ignored"], self.pipeline.push, status,
                               lambda level: self.post(self.set_level, level))
        self.ts3 = TS3Query(self.config["api_key"], self.speakers,
                            lambda text: self.post(self.names_status.configure, {"text": text}),
                            lambda name: self.post(self.add_person, name))
        self.capture.segmenter.set_speed(self.config["speed"])
        for thread in (self.pipeline, self.ts3, self.capture):
            thread.start()
        self.start_button.configure(text="Parar")
        if not self.recognizer.gpu:
            self.names_status.configure(text="Aviso: placa NVIDIA não encontrada, vai ficar lento.")

    def stop(self) -> None:
        self.running = False
        for thread in (self.capture, self.ts3, self.pipeline):
            thread.stop()
        self.speakers.clear()
        self.start_button.configure(text="Iniciar")
        self.set_status("Parado.")
        self.set_level(0)

    def show_caption(self, session: int, caption) -> None:
        if not self.running or session != self.session:
            return
        self.overlay.show(session * 100000 + caption.number, caption.name, caption.text)
        if not caption.final:
            return
        self.set_status(f"Ouvindo o TeamSpeak. Atraso: {caption.delay:.1f} s")
        line = save_history(caption.name, caption.text)
        self.history.configure(state="normal")
        if caption.name:
            tag = f"c{self.config.color_for(caption.name)}"
            self.history.tag_configure(tag, foreground=self.config.color_for(caption.name.split(" + ")[0]))
            self.history.insert("end", line[:11])
            self.history.insert("end", f"{caption.name}: ", tag)
            self.history.insert("end", caption.text + "\n")
        else:
            self.history.insert("end", line + "\n")
        self.history.see("end")
        self.history.configure(state="disabled")

    def send_reply(self) -> None:
        text, language = self.reply.get().strip(), self.reply_language.get()
        if not text:
            return
        if self.translator is None:
            self.load_models(self.send_reply)
            return

        def work():
            try:
                out = self.translator.translate(text, "pt", LANGUAGES[language][0], self.config["engine"])
                self.post(self._copy, out)
            except Exception as e:
                self.post(self.set_status, f"Não consegui traduzir a resposta: {e}")

        threading.Thread(target=work, daemon=True).start()

    def _copy(self, text: str) -> None:
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.reply_label.configure(text=f"Copiado, cole no chat com Ctrl+V: {text}", fg=ACCENT, wraplength=590)
        self.reply.set("")

    def close(self) -> None:
        if self.running:
            self.stop()
        self.config.save()
        self.root.destroy()


def main() -> None:
    if sys.stdout is None or sys.stderr is None:  # aberto pelo pythonw: grava um log
        sys.stdout = sys.stderr = open(HOME / "rike.log", "w", encoding="utf-8", buffering=1)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW(None, False, "RikeTranslator")
    if ctypes.get_last_error() == 183:
        ctypes.windll.user32.MessageBoxW(None, "O Rike Translator já está aberto.", "Rike Translator", 0x40)
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass
    root = tk.Tk()
    app = App(root)
    root.update_idletasks()
    try:  # barra de título escura
        handle = ctypes.windll.user32.GetAncestor(root.winfo_id(), 2)
        on = ctypes.c_int(1)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(handle, 20, ctypes.byref(on), 4)
    except OSError:
        pass
    from . import hotkeys
    hotkeys.listen(lambda action: app.post(app.on_key, action))
    root.mainloop()
    os._exit(0)


if __name__ == "__main__":
    main()
