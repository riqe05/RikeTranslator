"""Assistente de primeira vez: TeamSpeak, chave (com prints) e teste da legenda."""
import socket
import threading
import tkinter as tk
from pathlib import Path

import customtkinter as ctk
from PIL import Image

from . import theme
from .audio import find_teamspeak
from .i18n import tr

PRINTS = Path(__file__).with_name("tutorial")
STEPS = 5


def test_key(key: str, host="127.0.0.1", port=25639):
    """True = aceita, False = recusada, None = ClientQuery não respondeu."""
    try:
        with socket.create_connection((host, port), timeout=3) as sock:
            sock.sendall(f"auth apikey={key}\n".encode())
            buffer = b""
            while b"error id=" not in buffer or not buffer.split(b"error id=")[1].count(b"\n"):
                data = sock.recv(4096)
                if not data:
                    return None
                buffer += data
            return buffer.split(b"error id=")[1].startswith(b"0 ")
    except OSError:
        return None


class Wizard:
    def __init__(self, app):
        self.app = app
        self.step = 0
        win = self.win = ctk.CTkToplevel(app.root, fg_color=theme.BG)
        win.title(tr("Assistente de primeira vez"))
        win.geometry("760x640")
        win.resizable(False, False)
        win.protocol("WM_DELETE_WINDOW", self.close)
        self.counter = theme.label(win, "", 12, theme.MUTED)
        self.counter.pack(fill="x", padx=24, pady=(18, 0))
        self.title = theme.label(win, "", 20, bold=True)
        self.title.pack(fill="x", padx=24, pady=(0, 10))
        bottom = ctk.CTkFrame(win, fg_color="transparent")
        bottom.pack(side="bottom", fill="x", padx=24, pady=18)
        self.next = theme.button(bottom, "", self.forward, primary=True, width=120)
        self.next.pack(side="right")
        self.back = theme.button(bottom, tr("Voltar"), self.backward)
        self.back.pack(side="right", padx=10)
        theme.button(bottom, tr("Pular"), self.close).pack(side="left")
        self.body = ctk.CTkFrame(win, fg_color="transparent")
        self.body.pack(fill="both", expand=True, padx=24)
        self.show()
        win.after(250, self._raise)
        win.after(300, self._icon)

    def _icon(self) -> None:
        from .app import set_icon
        if self.win.winfo_exists():
            set_icon(self.win)

    def _raise(self) -> None:
        if self.win.winfo_exists():
            self.win.lift()
            self.win.focus_force()

    def forward(self) -> None:
        if self.step == STEPS - 1:
            self.close()
        else:
            self.step += 1
            self.show()

    def backward(self) -> None:
        if self.step:
            self.step -= 1
            self.show()

    def show(self) -> None:
        for child in self.body.winfo_children():
            child.destroy()
        self.counter.configure(text=tr("Passo {n} de {total}", n=self.step + 1, total=STEPS))
        self.next.configure(text=tr("Concluir" if self.step == STEPS - 1 else "Avançar"))
        self.back.configure(state="normal" if self.step else "disabled")
        (self._teamspeak, self._menu, self._addons, self._key, self._test)[self.step]()

    def _canvas(self, height: int):
        scale = ctk.ScalingTracker.get_widget_scaling(self.win)
        canvas = tk.Canvas(self.body, width=int(712 * scale), height=int(height * scale), bg=theme.CARD,
                           highlightthickness=0)
        canvas.pack(pady=(0, 12))

        def fit():
            if canvas.winfo_exists():
                canvas.move("all", 100, 0)
                canvas.scale("all", 0, 0, scale, scale)

        canvas.after_idle(fit)
        return canvas

    def _box(self, canvas, x, y, w, h, text="", fill=theme.SELECTED, color=theme.TEXT, outline=""):
        canvas.create_rectangle(x, y, x + w, y + h, fill=fill, outline=outline, width=2)
        if text:
            canvas.create_text(x + w / 2, y + h / 2, text=text, fill=color, font=("Segoe UI", 10))

    def _teamspeak(self) -> None:
        self.title.configure(text=tr("1. Abra o TeamSpeak 3"))
        c = self._canvas(220)
        self._box(c, 106, 30, 300, 160, fill=theme.BG, outline=theme.BORDER)
        self._box(c, 106, 30, 300, 30, "TeamSpeak 3")
        for i, name in enumerate(("Rike", "Mehmet", "Veli")):
            c.create_oval(130, 82 + i * 30, 142, 94 + i * 30, fill=theme.ACCENT, width=0)
            c.create_text(154, 88 + i * 30, text=name, anchor="w", fill=theme.TEXT, font=("Segoe UI", 11))
        status = theme.label(self.body, "", 14, anchor="center")
        status.pack(fill="x")

        def refresh():
            if not status.winfo_exists():
                return
            try:
                found = find_teamspeak() is not None
            except Exception:
                found = False
            status.configure(text="● " + tr("TeamSpeak encontrado." if found else
                                             "TeamSpeak não encontrado. Abra o programa."),
                             text_color=theme.GREEN if found else theme.RED)
            status.after(1500, refresh)

        refresh()

    def _text(self, text: str) -> None:
        theme.label(self.body, tr(text), 14, theme.SOFT, wraplength=700).pack(fill="x", pady=(0, 10))

    def _print(self, name: str, height: int) -> None:
        """Print do TeamSpeak, com os números de onde clicar."""
        image = Image.open(PRINTS / name)
        ratio = min(712 / image.width, height / image.height)
        picture = ctk.CTkImage(light_image=image, size=(round(image.width * ratio), round(image.height * ratio)))
        ctk.CTkLabel(self.body, image=picture, text="").pack()

    def _menu(self) -> None:
        self.title.configure(text=tr("2. Abra as opções do TeamSpeak"))
        self._text("No menu Ferramentas (Tools), clique em Opções (Options), no número 1.")
        self._print("1-menu.png", 390)

    def _addons(self) -> None:
        self.title.configure(text=tr("3. Abra o ClientQuery"))
        self._text("Clique em Complementos (Addons) (2). No ClientQuery, confira se está ativado (Enabled) (3) "
                   "e clique em Configurações (Settings) (4).")
        self._print("2-addons.png", 390)

    def _key(self) -> None:
        self.title.configure(text=tr("4. Copie a chave"))
        self._text("Selecione a chave em API Key (5), copie com Ctrl+C e cole no campo abaixo com Ctrl+V.")
        self._print("3-chave.png", 300)
        row = ctk.CTkFrame(self.body, fg_color="transparent")
        row.pack(fill="x")
        field = theme.entry(row, self.app.key, height=36, show="•")
        field.pack(side="left", fill="x", expand=True, padx=(0, 10))
        row.pack_configure(pady=(10, 0))
        note = theme.label(self.body, "", 13)

        def check():
            key = self.app.config["api_key"]
            if not key:
                note.configure(text=tr("Cole a chave primeiro."), text_color=theme.MUTED)
                return

            def work():
                result = test_key(key)
                self.app.post(answer, result)

            def answer(result):
                if note.winfo_exists():
                    text = {True: "Chave aceita.", False: "Chave recusada.",
                            None: "Não consegui falar com o ClientQuery. Ele está ativado?"}[result]
                    note.configure(text=tr(text), text_color=theme.GREEN if result else theme.RED)

            threading.Thread(target=work, daemon=True).start()

        theme.button(row, tr("Testar chave"), check, width=120).pack(side="right")
        note.pack(fill="x", pady=(6, 0))

    def _test(self) -> None:
        self.title.configure(text=tr("5. Teste a legenda"))
        theme.label(self.body, tr("Aperte Iniciar e peça para alguém falar no seu canal."), 13, theme.SOFT,
                    wraplength=500).pack(fill="x", pady=(0, 8))
        c = self._canvas(190)
        self._box(c, 30, 30, 452, 130, fill="#0b0c0f", outline=theme.BORDER)
        self._box(c, 54, 96, 404, 44, fill=theme.CARD)
        name = c.create_text(70, 118, text="Mehmet:", anchor="w", fill=theme.ACCENT, font=("Segoe UI", 11, "bold"))
        c.create_text(c.bbox(name)[2] + 16, 118, text=tr("Assim vai ficar a legenda."), anchor="w", fill=theme.TEXT,
                      font=("Segoe UI", 11))
        row = ctk.CTkFrame(self.body, fg_color="transparent")
        row.pack(fill="x")
        theme.button(row, tr("Iniciar/Parar"), self.app.toggle, primary=True, width=130).pack(side="left")
        self.result = theme.label(row, "", 13, wraplength=360)
        self.result.pack(side="left", padx=12)
        self.works = False
        self._follow(self.result)

    def _follow(self, label) -> None:
        if label.winfo_exists() and not self.works:
            label.configure(text="● " + self.app.states["voice"][0],
                            text_color=theme.GREEN if self.app.listening else theme.RED)
            label.after(400, lambda: self._follow(label))

    def caption_arrived(self) -> None:
        if self.step == STEPS - 1 and self.result.winfo_exists():
            self.works = True
            self.result.configure(text=tr("Funcionou! A legenda apareceu."), text_color=theme.GREEN)

    def close(self) -> None:
        self.app.set("wizard_done", True)
        self.app.wizard = None
        self.win.destroy()
