"""Trecho de fala -> texto -> tradução -> legenda, numa thread só. Frases prontas têm prioridade sobre prévias."""
import threading
import time
from collections import deque
from dataclasses import dataclass
from difflib import SequenceMatcher

from . import announcer, gamechat, pirata
from .config import AUTO, LANGUAGES
from .corrections import Corrections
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
    source: str = ""  # frase original
    language: str = ""  # código do idioma original
    engine: str = ""  # quem traduziu: offline, google ou "" (frase pronta ou corrigida)
    who: tuple = ()  # chat do jogo: (número, nick lido)
    general: bool = False  # veio do chat geral do servidor
    picture: object = None  # nick recortado do jogo
    notice: bool = False  # anúncio da aliança ou poke


class Pipeline(threading.Thread):
    def __init__(self, config, speakers, dictionary, recognizer, translator, on_caption, on_status,
                 corrections=None):
        super().__init__(daemon=True, name="pipeline")
        self.config, self.speakers, self.dictionary = config, speakers, dictionary
        self.recognizer, self.translator = recognizer, translator
        self.on_caption, self.on_status = on_caption, on_status
        self.corrections = corrections or Corrections()
        self.cv = threading.Condition()
        self.finals: deque = deque(maxlen=4)
        self.chats: deque = deque(maxlen=8)
        self.games: deque = deque(maxlen=20)  # ao voltar para o jogo chegam várias de uma vez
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

    def push_chat(self, name: str, text: str, general: bool = False, poke: bool = False) -> None:
        with self.cv:
            self.chats.append((name, text[:600], general, poke))
            self.cv.notify()

    def push_game(self, name: str, text: str, who: tuple = (), picture=None) -> None:
        with self.cv:
            self.games.append((name, text[:600], who, picture))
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

    def process_chat(self, name: str, text: str, general: bool = False, poke: bool = False):
        chosen = self.config.language_of(name)
        source = self.heard.get(name, self.last_language) if chosen == AUTO else LANGUAGES[chosen][0]
        out, engine = self.translate(text, source, chat=True)
        return Caption(0, name, out, True, 0.0, True, False, text, source, engine, general=general,
                       notice=poke) if out else None

    def translate(self, text: str, source: str, final: bool = True, game: bool = False, chat: bool = False) -> tuple:
        """(tradução, quem traduziu). O que a pessoa corrigiu à mão vem antes de tudo."""
        target = self.target()
        if right := self.corrections.phrase(text, source, target):
            return right, ""
        if game and target == "pt" and (ready := pirata.phrase(text, source)):
            return self.dictionary.apply(ready), ""
        engine = "google" if (game or chat) and self.config["chat_google"] else self.config["engine"]
        out = self.translator.translate(pirata.expand(text, source) if game else text, source, target, engine, final)
        if engine == "google" and (not final or time.monotonic() < getattr(self.translator, "blocked_until", 0)):
            engine = "offline"  # o Google falhou e o PC assumiu
        if out.startswith("- ") and not text.lstrip().startswith("-"):  # o tradutor às vezes inventa um travessão
            out = out[2:]
        return self.dictionary.apply(out), engine

    def process_game(self, name: str, text: str, who: tuple = (), picture=None):
        """Cada mensagem do jogo pode estar num idioma diferente."""
        # a própria legenda em cima do chat seria lida de volta
        if any(len(old) > 8 and SequenceMatcher(None, old.lower(), text.lower()).ratio() > 0.8 for old in self.shown):
            return None
        source = pirata.known(text) or gamechat.detect(text)
        if source == self.target():
            return None
        notice, name = name.startswith(gamechat.ANNOUNCED), name.removeprefix(gamechat.ANNOUNCED)
        out, engine = self.translate(text, source, game=True)
        self.shown.append(out)
        return Caption(0, name, out, True, 0.0, True, True, text, source, engine, who,
                       picture=picture, notice=notice) if out else None

    def process(self, segment):
        name = self.speakers.between(segment.begin, segment.end, self.config["ignored"])
        chosen = self.config.language_of(name)
        language = None if chosen == AUTO else LANGUAGES[chosen][0]
        text, detected = self.recognizer.transcribe(segment.pcm, language)
        if not text or announcer.is_notice(text, name):
            return None
        self.last_language = self.heard[name] = language or detected
        out, engine = self.translate(text, self.last_language, segment.final)
        if not out or announcer.is_notice(out, name):
            return None
        return Caption(segment.number, name, out if segment.final else out.rstrip(" .!?") + "…",
                       segment.final, time.monotonic() - segment.end, source=text,
                       language=self.last_language, engine=engine)
