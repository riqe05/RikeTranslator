"""Prévia da legenda na tela Legenda: um pedaço de mar com a legenda por cima, que muda junto com os ajustes."""
import tkinter as tk
from tkinter import font as tkfont

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFilter, ImageTk

from . import theme
from .i18n import tr
from .layout import darken, is_light, layout
from .overlay import PAD, PAD_Y, RADIUS


def sea(width: int, height: int) -> Image.Image:
    """Mar de exemplo, com uma ilha no canto."""
    column = Image.new("RGB", (1, height))
    for y in range(height):
        t = y / max(1, height - 1)
        column.putpixel((0, y), (int(18 + 18 * t), int(88 + 34 * t), int(122 + 38 * t)))
    image = column.resize((width, height))
    draw = ImageDraw.Draw(image)
    for i in range(width * height // 1500):
        x, y = (i * 137) % width, (i * 71) % height
        draw.arc((x, y, x + 44, y + 12), 200, 340, fill=(74, 152, 182), width=2)
    side = int(height * 1.5)
    draw.ellipse((width - side, -side // 2, width + side // 2, side // 2), fill=(196, 176, 112))
    draw.ellipse((width - side + 22, -side // 2, width + side // 2, side // 2 - 18), fill=(76, 130, 70))
    return image.filter(ImageFilter.GaussianBlur(0.8))


def _mix(color: str, under: str, share: float) -> str:
    parts = [round(int(color[i:i + 2], 16) * share + int(under[i:i + 2], 16) * (1 - share)) for i in (1, 3, 5)]
    return "#" + "".join(f"{p:02x}" for p in parts)


class CaptionSample:
    def __init__(self, parent, config):
        self.config = config
        self.scale = ctk.ScalingTracker.get_widget_scaling(parent)
        self.canvas = tk.Canvas(parent, height=int(136 * self.scale), highlightthickness=0, bg=theme.BG)
        self.canvas.pack(fill="x", padx=(0, int(6 * self.scale)))
        self.canvas.bind("<Configure>", self._resized)
        self.sea = None

    def _resized(self, _event=None) -> None:
        self.draw()

    def draw(self) -> None:
        if not self.canvas.winfo_exists():
            return
        width, height = self.canvas.winfo_width(), self.canvas.winfo_height()
        if width < 50:
            return
        if self.sea is None or self.sea.size != (width, height):
            self.sea = sea(width, height)
        size, background = self.config["font_size"], self.config["background"]
        normal = tkfont.Font(family=theme.FAMILY, size=size)
        bold = tkfont.Font(family=theme.FAMILY, size=size, weight="bold")
        line = normal.metrics("linespace")
        box = min(width - 24, int(520 * self.scale) + size * 6)
        fits = max(1, (height - 8 - 2 * PAD_Y) // line)
        rows = layout([("Kaptan", "#f2c14e", tr("Mais navios na ilha!"), False, None),
                       ("Mehmet", "#5ec8ff", tr("Vamos pelo lado direito."), False, None)],
                      box - 2 * PAD, normal.measure, bold.measure)[-min(2, fits):]
        tall = len(rows) * line + 2 * PAD_Y
        left, top = (width - box) // 2, (height - tall) // 2
        opacity = 1 - self.config["transparency"] / 100
        back = opacity * (1 - self.config["background_transparency"] / 100)
        big = Image.new("L", (box * 3, tall * 3))
        ImageDraw.Draw(big).rounded_rectangle((0, 0, box * 3 - 1, tall * 3 - 1), RADIUS * 3, fill=round(255 * back))
        picture = self.sea.copy()
        picture.paste(Image.new("RGB", (box, tall), background), (left, top), big.resize((box, tall), Image.LANCZOS))
        under = "#%02x%02x%02x" % picture.crop((left + 8, top + 8, left + box - 8, top + tall - 8)).resize((1, 1)).getpixel((0, 0))
        self.image = ImageTk.PhotoImage(picture, master=self.canvas)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=self.image, anchor="nw")
        light = is_light(background)
        for i, (prefix, color, text, _marked, _picture) in enumerate(rows):
            y = top + PAD_Y + i * line
            color = darken(color) if light else color
            self.canvas.create_text(left + PAD, y, text=prefix, anchor="nw", font=bold, fill=_mix(color, under, opacity))
            self.canvas.create_text(left + PAD + bold.measure(prefix), y, text=text, anchor="nw", font=normal,
                                    fill=_mix("#000000" if light else "#ffffff", under, opacity))
