"""Chat do jogo: lê uma área da tela, separa as mensagens novas e descobre o idioma de cada uma."""
import re
import sys
import threading
from collections import deque
from difflib import SequenceMatcher

# "389 | [SAS] Nome: mensagem"  (o número e a barra podem faltar quando há a tag)
HEADER = re.compile(r"^\s*(?:(\d{1,5})\s*[|¦Il!]?\s*(?=\[)|(\d{1,5})\s*[|¦]\s*|(?=\[[^\]]{1,8}\]))(.*)$")
NOISE = re.compile(r"^(?:a*(?:ja|je|ji|ha|he|ah|ka|rs|kk)[jahekirs]*|x+d+|lo+l+|k{2,}|v|d|o_o)$", re.I)

WORDS = {
    "en": "the and you is are i we they for to of my your what help need go come at on it this that yes no please thanks "
          "have get me him her how where why when attack ship island guild fleet run kill bro not can do dont",
    "es": "el la los las que de del y en un una es son no si por para con como pero mas más muy yo tu tú nos me te le lo "
          "ya vamos ayuda donde dónde ahora aqui aquí bueno hola gracias barco isla deja solo tiempo",
    "tr": "bir bu şu ve ben sen biz siz o ne mi mı mu mü var yok da de için ile gel git gelin abi kanka tamam evet hayır "
          "hayir selam merhaba nasıl nasil neden nerede lazım lazim yardım yardim gemi ada çok cok iyi oyun adam ya",
    "pt": "o os as que de do da e em um uma é são não nao sim por para com como mas mais muito eu você voce nós me te "
          "ele ela já vamos ajuda onde agora aqui bom oi obrigado navio ilha deixa só tempo estou está",
}
WORDS = {code: frozenset(text.split()) for code, text in WORDS.items()}


def detect(text: str) -> str:
    """"en", "es", "tr" ou "pt". Frases de chat são curtas: primeiro as letras, depois as palavras."""
    low = text.lower()
    if re.search(r"[ğşı]|İ", text):
        return "tr"
    if re.search(r"[¿¡ñ]", low):
        return "es"
    if re.search(r"[ãõ]", low):
        return "pt"
    words = re.findall(r"[^\W\d_]+", low)
    score = {code: sum(w in known for w in words) for code, known in WORDS.items()}
    best = sorted(score, key=score.get, reverse=True)
    if score[best[0]] > score[best[1]]:
        return best[0]
    try:
        import py3langid
        py3langid.set_languages(["en", "es", "tr"])  # português só pelas palavras, para não engolir espanhol
        return py3langid.classify(low)[0]
    except Exception as e:
        print(f"[idioma] {type(e).__name__}: {e}")
        return "en"


def join_lines(boxes) -> list:
    """boxes: (x, y_topo, y_base, texto) do leitor -> linhas de cima para baixo."""
    lines: list = []
    for x, top, bottom, text in sorted(boxes, key=lambda b: (b[1] + b[2]) / 2):
        middle = (top + bottom) / 2
        if lines and middle < lines[-1][0]:
            lines[-1][1].append((x, text))
        else:
            lines.append((bottom - (bottom - top) * 0.25, [(x, text)]))
    return [" ".join(t for _x, t in sorted(parts)) for _limit, parts in lines]


def clean_name(name: str) -> str:
    name = re.sub(r"[^\w\[\] ]+", " ", name)
    return re.sub(r"\s+", " ", name).strip()[:28]


def parse(lines: list) -> list:
    """Linhas -> (número, nome, mensagem). Linhas sem cabeçalho continuam a mensagem de cima."""
    has_header = any(HEADER.match(line) for line in lines)
    out: list = []
    current = None
    for line in lines:
        line = line.strip()
        header = HEADER.match(line)
        if header:
            number, rest = header.group(1) or header.group(2) or "", header.group(3)
            name, colon, text = rest.partition(":")
            current = [number, clean_name(name), text.strip()] if colon else None
            if current:
                out.append(current)
        elif not has_header:  # chat sem número nem tag: "Nome: mensagem"
            name, colon, text = line.partition(":")
            out.append(["", clean_name(name), text.strip()] if colon else ["", "", line])
        elif current and line:
            current[2] = f"{current[2]} {line}".strip()
    return [tuple(m) for m in out]


def worth_translating(text: str) -> bool:
    """Risadas, carinhas e letras soltas ficam de fora."""
    words = re.findall(r"[^\W\d_]+", text)
    return sum(map(len, words)) >= 2 and not all(NOISE.match(w) for w in words)


def _key(text: str) -> str:
    return "".join(c for c in text.lower() if c.isalnum())


class Memory:
    """Lembra o que já foi mostrado. A leitura varia um pouco de uma vez para outra."""

    def __init__(self):
        self.seen: deque = deque(maxlen=80)
        self.first = True

    def new(self, messages: list) -> list:
        fresh = []
        for number, name, text in messages:
            key = _key(text)
            known = any(n == number and (k == key or (len(key) > 5 and SequenceMatcher(None, k, key).ratio() > 0.85))
                        for n, k in self.seen)
            if not known:
                self.seen.append((number, key))
                if worth_translating(text):
                    fresh.append((name, text))
        if self.first and messages:  # ao ligar, não despeja o chat inteiro na tela
            self.first, fresh = False, fresh[-2:]
        return fresh


class Reader:
    """Leitor de texto em imagem (roda no processador, não disputa a placa de vídeo)."""

    def __init__(self):
        from rapidocr import RapidOCR
        self.ocr = RapidOCR(params={"Global.log_level": "critical"})

    def lines(self, image) -> list:
        import numpy as np
        pixels = np.asarray(image.convert("RGB"))
        result = self.ocr(pixels[:, :, ::-1].copy(), use_det=True, use_cls=False, use_rec=True)
        if getattr(result, "boxes", None) is None or result.txts is None:
            return []
        boxes = [(b[:, 0].min(), b[:, 1].min(), b[:, 1].max(), b[:, 0].max(), t)
                 for b, t in zip(result.boxes, result.txts)]
        return join_lines([(float(x), float(top), float(bottom), self._only_message(pixels, x, top, bottom, right, t))
                           for x, top, bottom, right, t in boxes])

    def _only_message(self, pixels, x, top, bottom, right, text: str) -> str:
        """O apelido é amarelo e a mensagem é branca: a cor diz onde um acaba e a outra começa."""
        header = HEADER.match(text)
        if not header:
            return text
        x, top, bottom, right = max(0, int(x)), max(0, int(top)), int(bottom) + 1, int(right) + 1
        line = pixels[top:bottom, x:right].astype(int)
        yellow = (line[:, :, 0] - line[:, :, 2] > 60) & (line[:, :, 0] > 110)
        columns = yellow.any(axis=0).nonzero()[0]
        if len(columns) < 10:  # outro esquema de cores: vale só o ":"
            return text
        start = x + int(columns[-1]) + 1
        if right - start < 12:
            return text
        found = self.ocr(pixels[top:bottom, start:right][:, :, ::-1].copy(), use_det=False, use_cls=False, use_rec=True)
        message = (found.txts or [""])[0]
        before, colon, after = message.partition(":")
        message = after if colon and len(before) <= 4 else message
        number, name = header.group(1) or header.group(2) or "", header.group(3)
        name = name.partition(":")[0]
        # sem ":" na leitura, a mensagem ficou grudada no apelido
        if ":" not in header.group(3):
            name = name[:max(3, len(name) - len(message.strip()))]
        return f"{number} | {name}: {message.strip()}" if number else f"{name}: {message.strip()}"


def grab(region):
    from PIL import ImageGrab
    x, y, w, h = region
    options = {"all_screens": True} if sys.platform == "win32" else {}
    return ImageGrab.grab(bbox=(x, y, x + w, y + h), **options)


class GameChat(threading.Thread):
    def __init__(self, region, on_message, on_error, reader=Reader, capture=grab, every=1.2):
        super().__init__(daemon=True, name="chat-do-jogo")
        self.region, self.on_message, self.on_error = region, on_message, on_error
        self.reader, self.capture, self.every = reader, capture, every
        self.memory = Memory()
        self.halted = threading.Event()
        self.last = None

    def stop(self) -> None:
        self.halted.set()

    def step(self, reader) -> None:
        image = self.capture(self.region())
        stamp = image.convert("L").tobytes()
        if stamp == self.last:  # nada mudou na tela: não gasta processador
            return
        self.last = stamp
        for name, text in self.memory.new(parse(reader.lines(image))):
            if not self.halted.is_set():
                self.on_message(name, text)

    def run(self) -> None:
        try:
            reader = self.reader()
        except Exception as e:
            print(f"[chat do jogo] {type(e).__name__}: {e}")
            self.on_error(e)
            return
        failed = False
        while not self.halted.is_set():
            try:
                self.step(reader)
                failed = False
            except Exception as e:
                print(f"[chat do jogo] {type(e).__name__}: {e}")
                if not failed:
                    self.on_error(e)
                failed = True
            self.halted.wait(self.every)
