"""Registro de erros: grava em arquivo e monta o relatório para copiar (sem chave nem conversas)."""
import platform
import re
import subprocess
import sys
import threading
import time
import traceback
from pathlib import Path

from . import __version__
from .config import HOME

PATH = HOME / "rike.log"


class _Log:
    def __init__(self, path: Path, other=None):
        self.path, self.other, self.lock = path, other, threading.Lock()

    def write(self, text: str) -> int:
        if self.other:
            self.other.write(text)
        if text.strip():
            with self.lock:
                try:
                    with open(self.path, "a", encoding="utf-8") as f:
                        f.write(f"{time.strftime('%d/%m %H:%M:%S')} {text.rstrip()}\n")
                except OSError:
                    pass
        return len(text)

    def flush(self) -> None:
        if self.other:
            self.other.flush()


def setup() -> None:
    try:
        if PATH.stat().st_size > 200_000:
            PATH.write_text("\n".join(PATH.read_text(encoding="utf-8", errors="replace").splitlines()[-200:]) + "\n",
                            encoding="utf-8")
    except OSError:
        pass
    sys.stdout, sys.stderr = _Log(PATH, sys.stdout), _Log(PATH, sys.stderr)
    sys.excepthook = lambda *e: print("".join(traceback.format_exception(*e)))
    threading.excepthook = lambda a: print("".join(
        traceback.format_exception(a.exc_type, a.exc_value, a.exc_traceback)))


def clean(text: str, api_key: str = "") -> str:
    if api_key:
        text = text.replace(api_key, "[chave]")
    text = re.sub(r"(apikey=)\S+", r"\1[chave]", text)
    text = re.sub(r"([?&]q=)[^&\s'\"]+", r"\1[texto]", text)
    text = re.sub(r"[A-Z0-9]{4}(-[A-Z0-9]{4}){5}", "[chave]", text)
    return text.replace(str(Path.home()), "%USERPROFILE%")


def gpu_name() -> str:
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"],
                             capture_output=True, text=True, timeout=5,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return out.stdout.strip() or "sem NVIDIA"
    except (OSError, subprocess.SubprocessError):
        return "sem NVIDIA"


def report(config) -> str:
    try:
        lines = PATH.read_text(encoding="utf-8", errors="replace").splitlines()[-80:]
    except OSError:
        lines = []
    head = [f"RikeTranslator {__version__}", f"{platform.system()} {platform.release()} ({platform.version()})",
            f"Python {platform.python_version()}", f"Placa: {gpu_name()}",
            "Ajustes: " + ", ".join(f"{k}={config[k]}" for k in ("language", "engine", "speed", "light_mode", "chat", "tray")),
            "--- erros recentes ---"]
    return clean("\n".join(head + (lines or ["(nenhum)"])), config["api_key"])
