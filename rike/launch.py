"""Abre o app. Se ele nem conseguir iniciar, grava o erro e avisa onde está."""
import ctypes
import traceback

from .config import HOME


def main() -> None:
    try:
        from .app import main as run
        run()
    except Exception:
        path = HOME / "rike.log"
        with open(path, "a", encoding="utf-8") as f:
            f.write(traceback.format_exc())
        ctypes.windll.user32.MessageBoxW(
            None, f"O RikeTranslator não conseguiu abrir.\nMande este arquivo para quem te ajuda:\n{path}",
            "RikeTranslator", 0x10)


if __name__ == "__main__":
    main()
