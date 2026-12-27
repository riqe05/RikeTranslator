"""Atalhos globais com RegisterHotKey."""
import ctypes
import threading
from ctypes import wintypes

KEYS = {"start": "S", "repeat": "R", "hide": "H", "move": "M", "reply": "T"}  # sempre com Ctrl+Alt
_HOTKEY, _ENABLE, _DISABLE = 0x0312, 0x8001, 0x8002


class Listener(threading.Thread):
    """O Windows exige que o atalho seja ligado e desligado na mesma thread que o escuta."""

    def __init__(self, on_key, disabled=()):
        super().__init__(daemon=True, name="hotkeys")
        self.on_key, self.disabled = on_key, set(disabled)
        self.actions = list(KEYS)
        self.ready = threading.Event()
        self.thread_id = 0

    def set_enabled(self, action: str, on: bool) -> None:
        if self.ready.wait(2):
            ctypes.windll.user32.PostThreadMessageW(self.thread_id, _ENABLE if on else _DISABLE,
                                                    self.actions.index(action) + 1, 0)

    def run(self) -> None:
        user = ctypes.windll.user32
        message = wintypes.MSG()
        user.PeekMessageW(ctypes.byref(message), None, 0, 0, 0)  # cria a fila de mensagens
        self.thread_id = ctypes.windll.kernel32.GetCurrentThreadId()
        for number, action in enumerate(self.actions, 1):
            if action not in self.disabled:
                self._register(number)
        self.ready.set()
        while user.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
            if message.message == _HOTKEY:
                self.on_key(self.actions[message.wParam - 1])
            elif message.message == _ENABLE:
                self._register(message.wParam)
            elif message.message == _DISABLE:
                user.UnregisterHotKey(None, message.wParam)

    def _register(self, number: int) -> None:
        key = KEYS[self.actions[number - 1]]
        if not ctypes.windll.user32.RegisterHotKey(None, number, 0x0001 | 0x0002 | 0x4000, ord(key)):
            print(f"[atalho] Ctrl+Alt+{key} já está em uso")
