"""Legenda por cima do jogo. Não recebe cliques, a não ser no modo "mover"."""
import ctypes
import sys
import time
import tkinter as tk
from tkinter import font as tkfont

from PIL import ImageTk

from . import nickname
from .i18n import tr
from .layout import darken, is_light, key_color, layout
from .theme import MARK

PAD, PAD_Y, RADIUS = 20, 11, 14


class Overlay:
    def __init__(self, root, config, prefix: str = "overlay", sample: str = "Rike"):
        """`prefix`: de quais ajustes vêm a posição e a largura (há uma legenda para a voz e outra para o jogo)."""
        self.config, self.sample = config, sample
        self.key_x, self.key_bottom, self.key_width = f"{prefix}_x", f"{prefix}_bottom", f"{prefix}_width"
        self.start = 0.22 if prefix == "game_overlay" else None  # altura inicial na tela
        self.captions: dict = {}  # número -> (nome, cor, texto, destaque, nick recortado)
        self.moving = False
        self.hidden = False
        self.until = 0.0
        # duas janelas sobrepostas: o fundo embaixo e o texto em cima,
        # para que cada um tenha a sua transparência
        self.back = tk.Toplevel(root)
        self.win = tk.Toplevel(root)
        for window in (self.back, self.win):
            window.overrideredirect(True)
            window.attributes("-topmost", True)
        self.apply_alpha()
        self.canvas = tk.Canvas(self.win, bg="#0c0d10", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        for widget in (self.canvas, self.back):
            widget.bind("<ButtonPress-1>", self._grab)
            widget.bind("<B1-Motion>", self._drag)
            widget.bind("<MouseWheel>", self._resize)
        self._hide()
        self._tick()

    def apply_alpha(self) -> None:
        transparency = max(0, min(80, self.config["transparency"]))
        opacity = 1 - transparency / 100
        self.win.attributes("-alpha", opacity)
        background = max(0, min(100, self.config["background_transparency"]))
        back = opacity * (1 - background / 100)
        if self.moving:
            back = max(back, 0.35)  # fundo invisível não dá para arrastar
        self.back.attributes("-alpha", back)

    def _hide(self) -> None:
        self.win.withdraw()
        self.back.withdraw()

    # posição guardada pela borda de baixo: a caixa cresce para cima
    def _place(self, height: int) -> None:
        width = self.config[self.key_width]
        x, bottom = self.config[self.key_x], self.config[self.key_bottom]
        if x is None:
            x = (self.win.winfo_screenwidth() - width) // 2
        if bottom is None:
            screen = self.win.winfo_screenheight()
            bottom = int(screen * self.start) if self.start else screen - 120
        self.x, self.bottom = x, bottom
        for window in (self.back, self.win):
            window.geometry(f"{width}x{height}+{x}+{bottom - height}")
        self._round(width, height)

    def _round(self, width: int, height: int) -> None:
        """Cantos arredondados no fundo (Windows)."""
        if sys.platform != "win32" or getattr(self, "shape", None) == (width, height):
            return
        self.shape = width, height
        gdi, user = ctypes.windll.gdi32, ctypes.windll.user32
        gdi.CreateRoundRectRgn.restype = ctypes.c_void_p
        region = gdi.CreateRoundRectRgn(0, 0, width + 1, height + 1, 2 * RADIUS, 2 * RADIUS)
        # a região passa a ser do Windows, que a apaga quando não precisar mais
        user.SetWindowRgn(ctypes.c_void_p(self._handle(self.back)), ctypes.c_void_p(region), True)

    def show(self, number: int, name: str, text: str, icon: str = "", color: str = None,
             marked: bool = False, picture=None) -> None:
        self.captions.pop(-1, None)  # tira o exemplo
        color = color or self.config.color_for(name.split(" + ")[0])
        self.captions[number] = (icon if picture else f"{icon} {name}".strip(), color, text, marked, picture)
        for old in list(self.captions)[:-3]:  # na ordem em que chegaram
            del self.captions[old]
        self.until = time.monotonic() + self.config["fade_seconds"]
        self.draw()

    def repeat(self) -> None:
        """"O que ele disse?": mostra de novo as últimas falas."""
        if self.captions:
            self.hidden = False
            self.until = time.monotonic() + max(6, self.config["fade_seconds"])
            self.draw()

    def replace(self, number: int, name: str, text: str, picture=None) -> None:
        """A frase foi traduzida de novo ou corrigida enquanto ainda estava na legenda."""
        if number in self.captions:
            old, color, _text, marked, _picture = self.captions[number]
            self.captions[number] = old if picture else name, color, text, marked, picture
            self.draw()

    def clear(self) -> None:
        """Some da tela e esquece as frases."""
        self.captions.clear()
        self.moving = False
        self.until = 0.0
        self.draw()

    def covers(self, region) -> bool:
        """A legenda está em cima desta área da tela?"""
        if not region or not hasattr(self, "x"):
            return False
        x, y, w, h = region
        return (self.x < x + w and self.x + self.config[self.key_width] > x
                and self.bottom - 60 < y + h and self.bottom > y)

    def preview(self) -> None:
        """Mostra a legenda por alguns segundos para conferir a aparência."""
        if not self.captions:
            self.captions[-1] = (tr("Exemplo") if self.start is None else tr(self.sample), "#5ec8ff", tr("Assim vai ficar a legenda."), False, None)
        self.repeat()

    def toggle_hidden(self) -> None:
        self.hidden = not self.hidden
        self.draw()

    def toggle_moving(self) -> None:
        self.moving = not self.moving
        if not self.moving:
            self.config.save()
        self.draw()

    def draw(self) -> None:
        visible = self.moving or (not self.hidden and self.captions and time.monotonic() < self.until)
        if not visible:
            self._hide()
            return
        size = self.config["font_size"]
        normal = tkfont.Font(family="Segoe UI", size=size)
        bold = tkfont.Font(family="Segoe UI", size=size, weight="bold")
        items = list(self.captions.values())
        if self.moving:  # o aviso indica o modo, sem borda
            items = [(tr(self.sample), "#5ec8ff", tr("Arraste para mover. Use a roda do mouse para a largura."), False, None)]
        line, light = normal.metrics("linespace"), is_light(self.config["background"])
        items = [(*item[:4], item[4] and ImageTk.PhotoImage(
            nickname.fit(item[4], int(line * 0.9), self.config[self.key_width] // 2, dark=light), master=self.canvas)) for item in items]
        rows = layout(items, self.config[self.key_width] - 2 * PAD, normal.measure, bold.measure)
        self.pictures = [row[4] for row in rows]  # o Tk não guarda as imagens sozinho
        self.canvas.delete("all")
        background = self.config["background"]
        self.back.configure(bg=background)
        if sys.platform == "win32":
            key = key_color(background)
            self.canvas.configure(bg=key)
            self.win.attributes("-transparentcolor", key)
        else:
            self.canvas.configure(bg=background)
        self.apply_alpha()
        for i, (prefix, color, text, marked, picture) in enumerate(rows):
            y = PAD_Y + i * line
            if prefix:
                color = darken(color) if light else color
                before = prefix[:-2] if picture else prefix
                self.canvas.create_text(PAD, y, text=before, anchor="nw", fill=color, font=bold)
                if picture:
                    self.canvas.create_image(PAD + bold.measure(before), y + line // 2, image=picture, anchor="w")
                    self.canvas.create_text(PAD + bold.measure(before) + picture.width(), y, text=": ", anchor="nw",
                                            fill=color, font=bold)
            left = PAD + bold.measure(prefix) + (picture.width() if picture else 0)
            self.canvas.create_text(left, y, text=text, anchor="nw", font=normal,
                                    fill=(darken(MARK) if light else MARK) if marked else "#000000" if light else "#ffffff")
        self._place(len(rows) * line + 2 * PAD_Y)
        for window in (self.back, self.win):
            window.deiconify()
            window.attributes("-topmost", True)
            self._click_through(window, not self.moving)
        self._stack()

    def raise_above(self) -> None:
        """Volta para a frente de tudo, inclusive da barra de tarefas, sem roubar o foco."""
        if self.config["above_all"] and self.win.state() != "withdrawn":
            self._stack()

    def _stack(self) -> None:
        """Põe o texto no topo e o fundo logo atrás dele."""
        if sys.platform != "win32":
            self.win.lift(self.back)
            return
        user = ctypes.windll.user32
        front, back = self._handle(self.win), self._handle(self.back)
        # -1 = sempre no topo; 0x13 = sem mover, sem redimensionar, sem ativar
        user.SetWindowPos(ctypes.c_void_p(front), ctypes.c_void_p(-1), 0, 0, 0, 0, 0x13)
        user.SetWindowPos(ctypes.c_void_p(back), ctypes.c_void_p(front), 0, 0, 0, 0, 0x13)

    def _handle(self, window):
        return ctypes.windll.user32.GetAncestor(window.winfo_id(), 2)

    def _click_through(self, window, on: bool) -> None:
        if sys.platform != "win32":
            return
        window.update_idletasks()
        user = ctypes.windll.user32
        handle = self._handle(window)
        style = user.GetWindowLongW(handle, -20) | 0x80000 | 0x80 | 0x08000000  # camada, sem barra, sem foco
        user.SetWindowLongW(handle, -20, style | 0x20 if on else style & ~0x20)

    def _grab(self, event) -> None:
        self._offset = (event.x_root - self.x, event.y_root - self.bottom)

    def _drag(self, event) -> None:
        if self.moving:
            self.config[self.key_x] = event.x_root - self._offset[0]
            self.config[self.key_bottom] = event.y_root - self._offset[1]
            self.draw()

    def _resize(self, event) -> None:
        if self.moving:
            step = 40 if event.delta > 0 else -40
            self.config[self.key_width] = max(320, min(1600, self.config[self.key_width] + step))
            self.draw()

    def _tick(self) -> None:
        if self.until and time.monotonic() >= self.until and not self.moving:
            self._hide()
        self.raise_above()
        self.win.after(100, self._tick)
