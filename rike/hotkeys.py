"""Atalhos globais com RegisterHotKey, com as teclas que a pessoa escolher."""
import ctypes
import sys
import threading

DEFAULT_KEYS = {"start": "Ctrl+Alt+S", "repeat": "Ctrl+Alt+R", "hide": "Ctrl+Alt+H", "move": "Ctrl+Alt+M",
                "reply": "Ctrl+Alt+T"}
MODIFIERS = {"Ctrl": 0x0002, "Alt": 0x0001, "Shift": 0x0004}
CODES = {**{c: ord(c) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"}, **{f"F{n}": 0x6F + n for n in range(1, 13)},
         **{f"Num{n}": 0x60 + n for n in range(10)}, "PageUp": 0x21, "PageDown": 0x22, "End": 0x23, "Home": 0x24,
         "Insert": 0x2D, "Delete": 0x2E}
NAMES = {code: name for name, code in CODES.items()}
_HOTKEY, _RELOAD = 0x0312, 0x8001


def parse(combo: str):
    """"Ctrl+Alt+S" -> (modificadores, tecla), ou None se não servir."""
    *modifiers, key = combo.split("+")
    if key not in CODES or any(m not in MODIFIERS for m in modifiers):
        return None
    if not {"Ctrl", "Alt"} & set(modifiers) and not (key[0] == "F" and len(key) > 1):
        return None  # uma letra sozinha deixaria de funcionar no jogo e no chat
    return sum(MODIFIERS[m] for m in set(modifiers)), CODES[key]


def pressed(event) -> str:
    """Teclas apertadas numa janela do app -> "Ctrl+Alt+S"; vazio se for só Ctrl, Alt ou uma tecla que não serve."""
    if sys.platform == "win32":
        state = ctypes.windll.user32.GetKeyState
        held = [name for name, code in (("Ctrl", 0x11), ("Alt", 0x12), ("Shift", 0x10)) if state(code) & 0x8000]
        key = NAMES.get(event.keycode, "")
    else:
        held = [name for name, bit in (("Ctrl", 4), ("Alt", 8), ("Shift", 1)) if event.state & bit]
        key = event.keysym.upper() if len(event.keysym) == 1 else event.keysym
    combo = "+".join([*held, key])
    return combo if key and parse(combo) else ""


class Listener(threading.Thread):
    """O Windows exige que o atalho seja ligado e desligado na mesma thread que o escuta."""

    def __init__(self, on_key, combos: dict, on_busy=lambda actions: None):
        """`on_busy` recebe as ações cujas teclas outro programa já usa."""
        super().__init__(daemon=True, name="hotkeys")
        self.on_key, self.on_busy = on_key, on_busy
        self.combos = dict(combos)
        self.active: dict = {}  # número do atalho -> ação
        self.ready = threading.Event()
        self.thread_id = 0

    def apply(self, combos: dict) -> None:
        self.combos = dict(combos)
        if self.ready.wait(2):
            ctypes.windll.user32.PostThreadMessageW(self.thread_id, _RELOAD, 0, 0)

    def run(self) -> None:
        from ctypes import wintypes
        user = ctypes.windll.user32
        message = wintypes.MSG()
        user.PeekMessageW(ctypes.byref(message), None, 0, 0, 0)  # cria a fila de mensagens
        self.thread_id = ctypes.windll.kernel32.GetCurrentThreadId()
        self._register(user)
        self.ready.set()
        while user.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
            if message.message == _HOTKEY and message.wParam in self.active:
                self.on_key(self.active[message.wParam])
            elif message.message == _RELOAD:
                self._register(user)

    def _register(self, user) -> None:
        for number in self.active:
            user.UnregisterHotKey(None, number)
        self.active, busy = {}, set()
        for number, (action, combo) in enumerate(self.combos.items(), 1):
            keys = parse(combo) if combo else None
            if keys is None:
                continue
            if user.RegisterHotKey(None, number, keys[0] | 0x4000, keys[1]):
                self.active[number] = action
            else:
                busy.add(action)
                print(f"[atalho] {combo} já está em uso")
        self.on_busy(busy)
