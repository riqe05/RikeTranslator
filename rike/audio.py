"""Áudio do TeamSpeak -> trechos de fala."""
import ctypes
import threading
import time
from collections import deque
from dataclasses import dataclass

import numpy as np

from .i18n import tr

SR = 16000
BLOCK = SR // 10          # 100 ms
TARGETS = ("ts3client_win64.exe", "ts3client_win32.exe")
LEVEL = 0.004             # o TeamSpeak manda silêncio digital quando ninguém fala


@dataclass
class Segment:
    number: int
    pcm: np.ndarray
    begin: float
    end: float
    final: bool


class BlockBuffer:
    """Blocos de 100 ms; completa com silêncio quando o Windows não manda nada."""

    def __init__(self, now: float):
        self.data = np.zeros(0, np.float32)
        self.last = self.clock = now

    def push(self, samples: np.ndarray, now: float) -> list:
        blocks = []
        if len(samples):
            self.data = np.concatenate([self.data, samples])
            self.last = self.clock = now
        while len(self.data) >= BLOCK:
            blocks.append(self.data[:BLOCK])
            self.data = self.data[BLOCK:]
        if not len(samples) and now - self.last >= 0.2:
            while now - self.clock >= 0.1:
                block = np.zeros(BLOCK, np.float32)
                block[:len(self.data)] = self.data
                self.data = self.data[:0]
                blocks.append(block)
                self.clock += 0.1
        return blocks


class Segmenter:
    """Fecha o trecho na pausa, na troca de pessoa ou em 7 s; a cada 0,8 s entrega uma prévia."""

    MIN_VOICE = 3  # em blocos de 100 ms, como os valores abaixo
    SPEEDS = {"Rápida": (3, 50, 5), "Equilibrada": (4, 70, 8), "Precisa": (7, 100, 15)}  # (pausa, máximo, prévia)

    def __init__(self):
        self.number = 0
        self.light = False  # modo leve: sem prévias
        self.before = deque(maxlen=2)
        self.set_speed("Equilibrada")
        self._reset()

    def set_speed(self, name: str) -> None:
        """Pode ser chamado com a tradução ligada."""
        self.SILENCE, self.MAX, self.PREVIEW = self.SPEEDS.get(name, self.SPEEDS["Equilibrada"])
        if self.light:
            self.PREVIEW = self.next_preview = self.MAX + 1

    HANDOFF = 3  # a outra pessoa precisa seguir sozinha por 0,3 s para a frase ser cortada

    def _reset(self):
        self.items: list = []  # (bloco, hora, tem voz)
        self.first = frozenset()  # quem começou a frase
        self.alone = 0  # há quantos blocos quem começou parou e outra pessoa segue falando
        self.joined = 0  # bloco em que essa outra pessoa entrou
        self.next_preview = self.PREVIEW

    def feed(self, block: np.ndarray, now: float, who: frozenset = frozenset()) -> list:
        voice = float(np.sqrt(np.mean(block * block))) > LEVEL
        out = []
        if not self.items:
            if not voice:
                self.before.append(block)
                return out
            self.items = [(b, now - 0.1 * n, False) for n, b in zip(range(len(self.before), 0, -1), self.before)]
            self.before.clear()
        self.items.append((block, now, voice))
        if voice and who:
            self.first = self.first or who
            if who <= self.first:
                self.joined = len(self.items)  # ainda só quem começou
            self.alone = 0 if who & self.first else self.alone + 1
            if self.alone >= self.HANDOFF:
                out += self._hand_over(who)
        quiet = next((n for n, item in enumerate(reversed(self.items)) if item[2]), len(self.items))
        if quiet >= self.SILENCE or len(self.items) >= self.MAX:
            out += self._close()
        elif voice and len(self.items) >= self.next_preview:
            self.next_preview = len(self.items) + self.PREVIEW
            out.append(self._segment(self.items, False))
        return out

    def _hand_over(self, who: frozenset) -> list:
        """Quem começou parou e outra pessoa continuou: vira outra frase, com o comecinho dela junto."""
        cut = len(self.items) - self.alone
        rest = self.items[max(self.joined, cut - 3):]
        self.items = self.items[:cut]
        out = self._close()
        self.items, self.first, self.joined = rest, who, len(rest)
        return out

    def _segment(self, items: list, final: bool) -> Segment:
        begin = next((now for _b, now, voice in items if voice), items[0][1]) - 0.1
        end = next((now for _b, now, voice in reversed(items) if voice), items[-1][1])
        return Segment(self.number, np.concatenate([b for b, _now, _voice in items]), begin, end, final)

    def _close(self) -> list:
        out = []
        if sum(voice for _b, _now, voice in self.items) >= self.MIN_VOICE:  # ignora cliques e avisos curtos
            out.append(self._segment(self.items, True))
        self.number += 1
        self._reset()
        return out


def find_teamspeak():
    import psutil
    for proc in psutil.process_iter(["name"]):
        if (proc.info["name"] or "").lower() in TARGETS:
            return proc.pid
    return None


class Capture(threading.Thread):
    def __init__(self, speakers, is_ignored, on_segment, on_status, on_level,
                 on_state=lambda on: None, on_error=lambda: None):
        super().__init__(daemon=True, name="audio")
        self.speakers, self.is_ignored = speakers, is_ignored
        self.on_segment, self.on_status, self.on_level = on_segment, on_status, on_level
        self.on_state, self.on_error = on_state, on_error
        self.segmenter = Segmenter()
        self._halt = threading.Event()

    def stop(self) -> None:
        self._halt.set()

    def handle(self, block: np.ndarray, now: float) -> None:
        who = self.speakers.now()
        if who and all(self.is_ignored(name) for name in who):
            block = np.zeros_like(block)  # só gente ignorada falando
        # quem "fala" sem parar esconderia a troca de pessoa
        who = frozenset(n for n in who - self.speakers.endless(now) if not self.is_ignored(n))
        for segment in self.segmenter.feed(block, now, who):
            self.on_segment(segment)

    def run(self) -> None:
        ctypes.windll.ole32.CoInitializeEx(None, 0)
        import psutil
        from .loopback import ProcessLoopback
        while not self._halt.is_set():
            try:
                pid = find_teamspeak()
                if pid is None:
                    self.on_state(False)
                    self.on_status(tr("Abra o TeamSpeak 3. Aguardando..."))
                    self._halt.wait(2)
                    continue
                with ProcessLoopback(pid) as source:
                    self.on_state(True)
                    self.on_status(tr("Ouvindo o TeamSpeak."))
                    buffer, checked = BlockBuffer(time.monotonic()), time.monotonic()
                    while not self._halt.is_set():
                        samples = source.read()
                        now = time.monotonic()
                        for block in buffer.push(samples, now):
                            self.on_level(float(np.abs(block).max()))
                            self.handle(block, now)
                        if now - checked > 2:
                            checked = now
                            if not psutil.pid_exists(pid):
                                break
            except Exception as e:
                print(f"[audio] {type(e).__name__}: {e}")
                self.on_state(False)
                self.on_status(tr("Falha na captura: {e}", e=e))
                self.on_error()
                self._halt.wait(3)
