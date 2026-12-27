"""Ícone ao lado do relógio, com o ponto de status."""
from .i18n import tr
from .icons import symbol


class Tray:
    """As opções chamam `on(ação)` de outra thread; quem recebe deve repassar para a janela."""

    def __init__(self, color: str, on):
        import pystray
        item = pystray.MenuItem
        menu = pystray.Menu(item(tr("Abrir"), lambda: on("open"), default=True),
                            item(tr("Iniciar/Parar"), lambda: on("start")),
                            item(tr("Sair"), lambda: on("quit")))
        self.icon = pystray.Icon("RikeTranslator", symbol(color), "RikeTranslator", menu)
        self.icon.run_detached()

    def set_color(self, color: str) -> None:
        self.icon.icon = symbol(color)

    def stop(self) -> None:
        self.icon.stop()
