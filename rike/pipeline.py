"""Trecho de fala -> texto -> tradução -> legenda, numa thread só. Frases prontas têm prioridade sobre prévias."""
import threading
import time
from collections import deque
from dataclasses import dataclass

from .config import AUTO, LANGUAGES


@dataclass
class Caption:
    number: int
    name: str
    text: str
    final: bool
    delay: float


class Pipeline(threading.Thread):
    def __init__(self, config, speakers, dictionary, recognizer, translator, on_caption, on_status):
        super().__init__(daemon=True, name="pipeline")
        self.config, self.speakers, self.dictionary = config, speakers, dictionary
        self.recognizer, self.translator = recognizer, translator
        self.on_caption, self.on_status = on_caption, on_status
        self.cv = threading.Condition()
        self.finals: deque = deque(maxlen=4)
        self.preview = None
        self.halted = False

    def push(self, segment) -> None:
        with self.cv:
            if segment.final:
                self.finals.append(segment)
                self.preview = None
            else:
                self.preview = segment
            self.cv.notify()

    def stop(self) -> None:
        with self.cv:
            self.halted = True
            self.cv.notify()

    def run(self) -> None:
        while True:
            with self.cv:
                self.cv.wait_for(lambda: self.halted or self.finals or self.preview)
                if self.halted:
                    return
                if self.finals:
                    segment = self.finals.popleft()
                else:
                    segment, self.preview = self.preview, None
            try:
                if caption := self.process(segment):
                    if not self.halted:
                        self.on_caption(caption)
            except Exception as e:
                print(f"[pipeline] {type(e).__name__}: {e}")
                self.on_status(f"Falha ao traduzir: {e}")

    def process(self, segment):
        chosen = self.config["language"]
        language = None if chosen == AUTO else LANGUAGES[chosen][0]
        text, detected = self.recognizer.transcribe(segment.pcm, language)
        if not text:
            return None
        name = self.speakers.between(segment.begin, segment.end)
        out = self.translator.translate(text, language or detected, "pt", self.config["engine"], segment.final)
        out = self.dictionary.apply(out)
        if not out:
            return None
        return Caption(segment.number, name, out if segment.final else out.rstrip(" .!?") + "…",
                       segment.final, time.monotonic() - segment.end)
