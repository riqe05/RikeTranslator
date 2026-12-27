"""Ícones de linha do menu e o símbolo do app, desenhados aqui para não depender de fonte."""
import customtkinter as ctk
from PIL import Image, ImageDraw

from . import theme

S = 8  # desenha 8x maior e reduz, para o traço ficar liso


def _strokes(name: str, line, circle, box) -> None:
    if name == "Ao vivo":
        line((4, 5), (20, 5), (20, 16), (9, 16), (4, 20), (4, 5))
    elif name == "Pessoas":
        circle(9, 8, 4)
        line((2.5, 20), (3.2, 17), (5.5, 15), (9, 14.4), (12.5, 15), (14.8, 17), (15.5, 20))
        line((16, 4.4), (18.4, 5.6), (19.2, 8), (18.4, 10.4), (16, 11.6))
        line((18.4, 14.8), (20.6, 17), (21.4, 20))
    elif name == "Legenda":
        box(3, 5, 21, 19)
        line((7, 15), (17, 15))
        line((7, 11), (11, 11))
    elif name == "Chat do jogo":
        circle(12, 5, 2.4)
        line((12, 7.4), (12, 21))
        line((7.5, 11), (16.5, 11))
        line((4, 14), (5.2, 17.6), (8, 20), (12, 21), (16, 20), (18.8, 17.6), (20, 14))
    else:  # Ajustes
        line((4, 7), (13, 7))
        line((19, 7), (20, 7))
        line((4, 17), (5, 17))
        line((11, 17), (20, 17))
        circle(16, 7, 2.6)
        circle(8, 17, 2.6)


def nav(name: str, color: str):
    image = Image.new("RGBA", (24 * S, 24 * S), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    width = 2 * S

    def line(*points):
        scaled = [(x * S, y * S) for x, y in points]
        draw.line(scaled, fill=color, width=width, joint="curve")
        for x, y in (scaled[0], scaled[-1]):
            draw.ellipse((x - S, y - S, x + S, y + S), fill=color)

    def circle(x, y, r):
        r += 1
        draw.ellipse(((x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S), outline=color, width=width)

    def box(x1, y1, x2, y2):
        draw.rounded_rectangle(((x1 - 1) * S, (y1 - 1) * S, (x2 + 1) * S, (y2 + 1) * S), 3 * S, outline=color, width=width)

    _strokes(name, line, circle, box)
    return ctk.CTkImage(light_image=image.resize((60, 60), Image.LANCZOS), size=(20, 20))


def symbol(dot: str = ""):
    """Quadrado com o "R" do app; `dot` acrescenta a bolinha de status."""
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((2, 2, 61, 61), 14, fill=theme.ACCENT)
    ink = theme.ON_ACCENT
    draw.line((20, 14, 20, 50), fill=ink, width=8)
    draw.arc((16, 14, 44, 36), -90, 90, fill=ink, width=8)
    draw.line((20, 17, 31, 17), fill=ink, width=7)
    draw.line((20, 33, 31, 33), fill=ink, width=7)
    draw.line((28, 34, 42, 50), fill=ink, width=8)
    if dot:
        draw.ellipse((40, 40, 63, 63), fill=dot, outline=theme.BG, width=3)
    return img
