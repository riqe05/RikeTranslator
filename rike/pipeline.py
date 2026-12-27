"""Trecho de fala -> texto -> tradução -> legenda, numa thread só. Frases prontas têm prioridade sobre prévias."""
import threading
import time
from collections import deque
from dataclasses import dataclass

from .config import AUTO, LANGUAGES
from .i18n import tr


@dataclass
class Caption:
    number: int
    name: str
    text: str
    final: bool
    delay: float
    chat: bool = False


class Pipeline(threading.Thread):
    def __init__(self, config, speakers, dictionary, recognizer, translator, on_caption, on_status):
        super().__init__(daemon=True, name="pipeline")
        self.config, self.speakers, self.dictionary = config, speakers, dictionary
        self.recognizer, self.translator = recognizer, translator
        self.on_caption, self.on_status = on_caption, on_status
        self.cv = threading.Condition()
        self.finals: deque = deque(maxlen=4)
        self.chats: deque = deque(maxlen=8)
        self.preview = None
        self.last_language = "tr"
        self.halted = False

    def push(self, segment) -> None:
        with self.cv:
            if segment.final:
                self.finals.append(segment)
                self.preview = None
            else:
                self.preview = segment
            self.cv.notify()

    def push_chat(self, name: str, text: str) -> None:
        with self.cv:
            self.chats.append((name, text[:600]))
            self.cv.notify()

    def stop(self) -> None:
        with self.cv:
            self.halted = True
            self.cv.notify()

    def run(self) -> None:
        while True:
            with self.cv:
                self.cv.wait_for(lambda: self.halted or self.finals or self.chats or self.preview)
                if self.halted:
                    return
                chat = segment = None
                if self.finals:
                    segment = self.finals.popleft()
                elif self.chats:
                    chat = self.chats.popleft()
                else:
                    segment, self.preview = self.preview, None
            try:
                if caption := (self.process_chat(*chat) if chat else self.process(segment)):
                    if not self.halted:
                        self.on_caption(caption)
            except Exception as e:
                print(f"[pipeline] {type(e).__name__}: {e}")
                self.on_status(tr("Falha ao traduzir: {e}", e=e))

    def target(self) -> str:
        return "en" if self.config["ui_language"] == "en" else "pt"

    def process_chat(self, name: str, text: str):
        chosen = self.config["language"]
        source = self.last_language if chosen == AUTO else LANGUAGES[chosen][0]
        out = self.dictionary.apply(self.translator.translate(text, source, self.target(), self.config["engine"], True))
        return Caption(0, name, out, True, 0.0, True) if out else None

    def process(self, segment):
        chosen = self.config["language"]
        language = None if chosen == AUTO else LANGUAGES[chosen][0]
        text, detected = self.recognizer.transcribe(segment.pcm, language)
        if not text:
            return None
        name = self.speakers.between(segment.begin, segment.end)
        self.last_language = language or detected
        out = self.translator.translate(text, self.last_language, self.target(), self.config["engine"], segment.final)
        out = self.dictionary.apply(out)
        if not out:
            return None
        return Caption(segment.number, name, out if segment.final else out.rstrip(" .!?") + "…",
                       segment.final, time.monotonic() - segment.end)
