"""Ícone ao lado do relógio, com o ponto de status."""
from .i18n import tr


def image(color: str):
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((2, 2, 61, 61), 14, fill="#60cdff")
    # letra "R" desenhada, para não depender de fonte
    draw.line((20, 14, 20, 50), fill="#06222e", width=8)
    draw.arc((16, 14, 44, 36), -90, 90, fill="#06222e", width=8)
    draw.line((20, 17, 31, 17), fill="#06222e", width=7)
    draw.line((20, 33, 31, 33), fill="#06222e", width=7)
    draw.line((28, 34, 42, 50), fill="#06222e", width=8)
    draw.ellipse((40, 40, 63, 63), fill=color, outline="#16181d", width=3)
    return img


class Tray:
    """As opções chamam `on(ação)` de outra thread; quem recebe deve repassar para a janela."""

    def __init__(self, color: str, on):
        import pystray
        item = pystray.MenuItem
        menu = pystray.Menu(item(tr("Abrir"), lambda: on("open"), default=True),
                            item(tr("Iniciar/Parar"), lambda: on("start")),
                            item(tr("Sair"), lambda: on("quit")))
        self.icon = pystray.Icon("RikeTranslator", image(color), "RikeTranslator", menu)
        self.icon.run_detached()

    def set_color(self, color: str) -> None:
        self.icon.icon = image(color)

    def stop(self) -> None:
        self.icon.stop()
