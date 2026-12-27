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

    def _reset(self):
        self.blocks, self.voiced, self.quiet, self.who = [], 0, 0, frozenset()
        self.begin = self.end = 0.0
        self.next_preview = self.PREVIEW

    def feed(self, block: np.ndarray, now: float, who: frozenset = frozenset()) -> list:
        voice = float(np.sqrt(np.mean(block * block))) > LEVEL
        out = []
        if self.blocks and voice and who and self.who and not who & self.who:
            out += self._close()  # outra pessoa começou sem pausa
        if not self.blocks:
            if not voice:
                self.before.append(block)
                return out
            self.blocks = list(self.before)
            self.before.clear()
            self.begin = now - 0.1
        self.blocks.append(block)
        if voice:
            self.voiced, self.quiet, self.end = self.voiced + 1, 0, now
            self.who = self.who | who
        else:
            self.quiet += 1
        if self.quiet >= self.SILENCE or len(self.blocks) >= self.MAX:
            out += self._close()
        elif voice and len(self.blocks) >= self.next_preview:
            self.next_preview = len(self.blocks) + self.PREVIEW
            out.append(Segment(self.number, np.concatenate(self.blocks), self.begin, self.end, False))
        return out

    def _close(self) -> list:
        out = []
        if self.voiced >= self.MIN_VOICE:  # ignora cliques e avisos curtos
            out.append(Segment(self.number, np.concatenate(self.blocks), self.begin, self.end, True))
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
