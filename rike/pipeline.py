"""Trecho de fala -> texto -> tradução -> legenda, numa thread só. Frases prontas têm prioridade sobre prévias."""
import threading
import time
from collections import deque
from dataclasses import dataclass
from difflib import SequenceMatcher

from . import gamechat, pirata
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
    game: bool = False  # veio do chat do jogo


class Pipeline(threading.Thread):
    def __init__(self, config, speakers, dictionary, recognizer, translator, on_caption, on_status):
        super().__init__(daemon=True, name="pipeline")
        self.config, self.speakers, self.dictionary = config, speakers, dictionary
        self.recognizer, self.translator = recognizer, translator
        self.on_caption, self.on_status = on_caption, on_status
        self.cv = threading.Condition()
        self.finals: deque = deque(maxlen=4)
        self.chats: deque = deque(maxlen=8)
        self.games: deque = deque(maxlen=6)
        self.shown: deque = deque(maxlen=6)  # últimas traduções do jogo
        self.preview = None
        self.last_language = "tr"
        self.heard: dict = {}  # último idioma ouvido de cada pessoa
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

    def push_game(self, name: str, text: str) -> None:
        with self.cv:
            self.games.append((name, text[:600]))
            self.cv.notify()

    def stop(self) -> None:
        with self.cv:
            self.halted = True
            self.cv.notify()

    def run(self) -> None:
        while True:
            with self.cv:
                self.cv.wait_for(lambda: self.halted or self.finals or self.chats or self.games or self.preview)
                if self.halted:
                    return
                chat = game = segment = None
                if self.finals:
                    segment = self.finals.popleft()
                elif self.chats:
                    chat = self.chats.popleft()
                elif self.games:
                    game = self.games.popleft()
                else:
                    segment, self.preview = self.preview, None
            try:
                if chat:
                    caption = self.process_chat(*chat)
                elif game:
                    caption = self.process_game(*game)
                else:
                    caption = self.process(segment)
                if caption:
                    if not self.halted:
                        self.on_caption(caption)
            except Exception as e:
                print(f"[pipeline] {type(e).__name__}: {e}")
                self.on_status(tr("Falha ao traduzir: {e}", e=e))

    def target(self) -> str:
        return "en" if self.config["ui_language"] == "en" else "pt"

    def process_chat(self, name: str, text: str):
        chosen = self.config.language_of(name)
        source = self.heard.get(name, self.last_language) if chosen == AUTO else LANGUAGES[chosen][0]
        out = self.dictionary.apply(self.translator.translate(text, source, self.target(), self.config["engine"], True))
        return Caption(0, name, out, True, 0.0, True) if out else None

    def process_game(self, name: str, text: str):
        """Cada mensagem do jogo pode estar num idioma diferente."""
        # a própria legenda em cima do chat seria lida de volta
        if any(len(old) > 8 and SequenceMatcher(None, old.lower(), text.lower()).ratio() > 0.8 for old in self.shown):
            return None
        source = pirata.known(text) or gamechat.detect(text)
        target = self.target()
        if source == target:
            return None
        out = pirata.phrase(text, source) if target == "pt" else None
        if out is None:
            out = self.translator.translate(pirata.expand(text, source), source, target, self.config["engine"], True)
        out = self.dictionary.apply(out)
        self.shown.append(out)
        return Caption(0, name, out, True, 0.0, True, True) if out else None

    def process(self, segment):
        name = self.speakers.between(segment.begin, segment.end, self.config["ignored"])
        chosen = self.config.language_of(name)
        language = None if chosen == AUTO else LANGUAGES[chosen][0]
        text, detected = self.recognizer.transcribe(segment.pcm, language)
        if not text:
            return None
        self.last_language = self.heard[name] = language or detected
        out = self.translator.translate(text, self.last_language, self.target(), self.config["engine"], segment.final)
        out = self.dictionary.apply(out)
        if not out:
            return None
        return Caption(segment.number, name, out if segment.final else out.rstrip(" .!?") + "…",
                       segment.final, time.monotonic() - segment.end)
