"""Atalhos globais com RegisterHotKey."""
import ctypes
import threading
from ctypes import wintypes

KEYS = {"start": "S", "repeat": "R", "hide": "H", "move": "M"}  # sempre com Ctrl+Alt


def listen(on_key) -> None:
    def run():
        user = ctypes.windll.user32
        actions = list(KEYS)
        for number, action in enumerate(actions, 1):
            if not user.RegisterHotKey(None, number, 0x0001 | 0x0002 | 0x4000, ord(KEYS[action])):
                print(f"[atalho] Ctrl+Alt+{KEYS[action]} já está em uso")
        message = wintypes.MSG()
        while user.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
            if message.message == 0x0312:
                on_key(actions[message.wParam - 1])

    threading.Thread(target=run, daemon=True, name="hotkeys").start()
