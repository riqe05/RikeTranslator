"""Chat do jogo: lê uma área da tela, separa as mensagens novas e descobre o idioma de cada uma."""
import re
import sys
import threading
import unicodedata
from collections import Counter, deque
from difflib import SequenceMatcher

from .i18n import tr

# "389 | [SAS] Nome: mensagem"  (o número e a barra podem faltar quando há a tag)
HEADER = re.compile(r"^\s*(?:(\d{1,5})\s*[|¦Il!]?\s*(?=\[)|(\d{1,5})\s*[|¦]\s*|(?=\[[^\]]{1,8}\]))(.*)$")
# "MOD | Nome: mensagem": moderadores não têm número
STAFF = re.compile(r"^\s*([A-Z]{2,10})\s*[|¦]\s*([^:]{1,40}:.*)$")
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


# letras de enfeite -> a letra que elas imitam
FANCY = str.maketrans("βΒĐƉΣΞΛλØøŁłЯИŦĦÐΦΔσιατυνηия", "BBDDEEΛΛOoLlRNTHDOAoiatuvnnr")
CLANS = {"2Λ2": "ƧΛƧ", "22": "ƧΛƧ", "2A2": "ƧΛƧ"}  # letras espelhadas que o leitor lê como números
KEEP = "çÇğĞıİöÖşŞüÜñÑãÃõÕ"


def clean_name(name: str) -> str:
    """Tira símbolos e troca letras de enfeite por letras comuns: βĐ -> BD, KØRPIØ -> KORPIO."""
    name = unicodedata.normalize("NFKC", re.sub("[™®©]", "", name)).translate(FANCY)
    name = "".join(c if c in KEEP else "".join(p for p in unicodedata.normalize("NFKD", c)
                                               if not unicodedata.combining(p)) for c in name)
    name = re.sub(r"\[\s*\]", " ", re.sub(r"[^\w\[\] ]+", " ", name))
    name = re.sub(r"(?<=\S)\s*\[\w?\s*\]?$", "", name.strip())  # enfeite de patente: 80[C★]
    if len(re.findall(r"[A-Za-z]", name)) >= 3:  # ideogramas só de enfeite em volta de um nome comum
        name = re.sub(r"[\u3040-\u30ff\u4e00-\u9fff]", " ", name)
    return re.sub(r"\s+", " ", name).strip()[:28]


def has_headers(lines: list) -> bool:
    return any(HEADER.match(line) or STAFF.match(line) for line in lines)


def parse(lines: list) -> list:
    """Linhas -> (número, nome, mensagem). Linhas sem cabeçalho continuam a mensagem de cima."""
    has_header = has_headers(lines)
    out: list = []
    current = None
    for line in lines:
        line = line.strip()
        header, staff = HEADER.match(line), STAFF.match(line)
        if staff:
            name, _colon, text = staff.group(2).partition(":")
            current = ["", f"{staff.group(1)} {clean_name(name)}", text.strip()]
            out.append(current)
        elif header:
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


def _alike(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


class Names:
    """Apelidos enfeitados saem diferentes a cada leitura. O número da pessoa não muda: juntando as
    leituras dele, fica a mais confiável."""

    def __init__(self, corrections=None):
        self.corrections = corrections  # nicks que a pessoa corrigiu à mão
        self.shown: dict = {}  # nome mostrado -> (número, nick lido), para poder corrigir
        self.people: dict = {}  # número -> [leituras de cada pessoa]
        self.tags: Counter = Counter()
        self.fixed: dict = {}  # nome já mostrado de cada pessoa: não fica mudando na tela

    @staticmethod
    def split(name: str) -> tuple:
        found = re.match(r"^\[?\s*(\w{1,6})\s*\]\s*(.*)$", name)
        if not found:
            return "", Names.undress(name.strip("[] "))
        tag = found.group(1)
        tag = CLANS.get(tag) or (tag.upper().replace("0", "O") if re.search(r"[^\W\d_]", tag) else tag)
        return tag, Names.undress(found.group(2))

    @staticmethod
    def undress(nick: str) -> str:
        """O 乂 dos dois lados do nome é lido como X."""
        return re.sub(r"^X([^\Wa-z_].{2,}?)X(\d*)$", r"\1\2", nick)

    def see(self, number: str, name: str) -> None:
        tag, nick = self.split(name)
        if not number or not nick:
            return
        if tag:
            self.tags[tag] += 1
        groups = self.people.setdefault(number, [])
        for readings in groups:
            if max(_alike(nick, other) for _tag, other in readings) >= 0.4:
                readings.append((tag, nick))
                return
        groups.append(deque([(tag, nick)], maxlen=40))

    def best(self, number: str, name: str) -> str:
        shown, nick = self._best(number, name)
        right = self.corrections and self.corrections.nick(number, nick)
        self.shown[right or shown] = number, nick
        return right or shown

    def _best(self, number: str, name: str) -> tuple:
        """(nome completo, só o nick)"""
        tag, nick = self.split(name)
        groups = self.people.get(number, [])
        if not groups:
            return name, name
        readings = max(groups, key=lambda r: max(_alike(nick, other) for _tag, other in r))
        nicks = Counter(other for _tag, other in readings)
        # a que mais se parece com todas as outras; no empate, a mais completa
        nick = max(nicks, key=lambda n: sum(k * _alike(n, o) for o, k in nicks.items()) / len(readings) + 0.02 * len(n))
        shown = self.fixed.get(id(readings), "")
        if len(nick) > len(shown) and (nicks[nick] > 1 or not shown):  # só troca por um mais completo e confirmado
            self.fixed[id(readings)] = nick
        nick = self.fixed[id(readings)]
        if len(re.findall(r"\w", nick)) < 2:
            nick = tr("Jogador {n}", n=number)
        tags = Counter(t for t, _nick in readings if t)
        if not tags:
            return nick, nick
        tag = tags.most_common(1)[0][0]
        for known, seen in self.tags.most_common(12):  # "OZ" e "BZ" são o clã BOZ, bem mais comum
            if seen >= 4 * self.tags[tag] and len(known) > len(tag) and _alike(known, tag) >= 0.7:
                tag = known
                break
        return f"[{tag}] {nick}", nick


def same_message(old: str, new: str) -> bool:
    """A mesma mensagem lida de novo, inteira ou com o fim escondido."""
    if len(new) <= 5 or len(old) <= 5:
        return old == new
    if SequenceMatcher(None, old, new).ratio() > 0.85:
        return True
    return len(new) >= 10 and len(new) < len(old) + 8 and SequenceMatcher(None, old[:len(new)], new).ratio() > 0.85


class Memory:
    """Lembra o que já foi mostrado. A leitura varia um pouco de uma vez para outra."""

    def __init__(self):
        self.seen: deque = deque(maxlen=80)
        self.first = True

    def new(self, messages: list) -> list:
        fresh = []
        for number, name, text in messages:
            key = _key(text)
            # o número também pode ser lido errado; em mensagem comprida, basta o texto
            known = any((n == number or len(key) > 14) and same_message(k, key) for n, k in self.seen)
            if not known:
                self.seen.append((number, key))
                if worth_translating(text):
                    fresh.append((name, text))
        if self.first and messages:  # ao ligar, não despeja o chat inteiro na tela
            self.first, fresh = False, fresh[-2:]
        return fresh


class Reader:
    """Leitor de texto em imagem (roda no processador, não disputa a placa de vídeo)."""

    def __init__(self, light: bool = False):
        from rapidocr import RapidOCR
        params = {"Global.log_level": "critical"}
        if light:
            params["EngineConfig.onnxruntime.intra_op_num_threads"] = 2
        self.ocr = RapidOCR(params=params)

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
        """O apelido é colorido (amarelo; azul ou vermelho nos moderadores) e a mensagem é branca:
        a cor diz onde um acaba e a outra começa."""
        x, top, bottom, right = max(0, int(x)), max(0, int(top)), int(bottom) + 1, int(right) + 1
        line = pixels[top:bottom, x:right].astype(int)
        height = bottom - top
        strong = line.max(axis=2)
        colored = (strong - line.min(axis=2) > 60) & (strong > 110)
        columns = [int(c) for c in colored.any(axis=0).nonzero()[0]]
        # o apelido vai até o primeiro trecho branco comprido; nicks citados na mensagem ficam nela
        name_columns = columns[:1]
        for column in columns[1:]:
            if column - name_columns[-1] > height * 2:
                break
            name_columns.append(column)
        has_name = len(name_columns) >= 10

        header, staff = HEADER.match(text), STAFF.match(text)
        if not header and not staff:
            if not has_name or ":" not in text:
                return text
            loose = re.match(r"^\s*(\d{1,5})\s+(\D.*)$", text)
            if loose and name_columns[0] < height * 4:  # a barra depois do número não foi lida
                text = f"{loose.group(1)} | {loose.group(2)}"
            elif name_columns[0] < height * 0.5 and self._staff_color(line, colored, name_columns):
                text = f"MOD | {re.sub(r'^[A-Z]{2,10}[ |¦]+', '', text)}"
            else:
                return text
            header, staff = HEADER.match(text), STAFF.match(text)
        if not has_name or not (header or staff):  # outro esquema de cores: vale só o ":"
            return text
        start = x + name_columns[-1] + 1
        if right - start < 12:
            return text
        found = self.ocr(pixels[top:bottom, start:right][:, :, ::-1].copy(), use_det=False, use_cls=False, use_rec=True)
        message = (found.txts or [""])[0]
        before, colon, after = message.partition(":")
        message = (after if colon and len(before) <= 4 else message).strip()
        if staff:
            return f"{staff.group(1)} | {staff.group(2).partition(':')[0]}: {message}"
        number, rest = header.group(1) or header.group(2) or "", header.group(3)
        name = rest.partition(":")[0]
        if ":" not in rest:  # sem ":" na leitura, a mensagem ficou grudada no apelido
            name = name[:max(3, len(name) - len(message))]
        return f"{number} | {name}: {message}" if number else f"{name}: {message}"

    @staticmethod
    def _staff_color(line, colored, columns) -> bool:
        """Azul ou vermelho, e não o amarelo dos jogadores."""
        part = line[:, columns[0]:columns[-1] + 1][colored[:, columns[0]:columns[-1] + 1]]
        red, green, blue = part.mean(axis=0)
        return blue > red + 40 or red > green * 2


def grab(region):
    from PIL import ImageGrab
    x, y, w, h = region
    options = {"all_screens": True} if sys.platform == "win32" else {}
    return ImageGrab.grab(bbox=(x, y, x + w, y + h), **options)


class GameChat(threading.Thread):
    def __init__(self, region, on_message, on_error, reader=Reader, capture=grab, light=False,
                 numbered=False, on_numbered=lambda: None, corrections=None):
        super().__init__(daemon=True, name="chat-do-jogo")
        self.region, self.on_message, self.on_error = region, on_message, on_error
        self.reader, self.capture, self.light, self.every = reader, capture, light, 3.0 if light else 1.2
        self.memory, self.names = Memory(), Names(corrections)
        self.numbered, self.on_numbered = numbered, on_numbered  # este chat tem "número | nome:"?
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
        lines = reader.lines(image)
        if has_headers(lines):
            if not self.numbered:
                self.numbered = True
                self.on_numbered()
        elif self.numbered:  # não é o chat: outra janela está na frente do jogo
            return
        messages = parse(lines)
        for number, name, _text in messages:
            self.names.see(number, name)
        for name, text in self.memory.new([(n, self.names.best(n, name), text) for n, name, text in messages]):
            if not self.halted.is_set():
                self.on_message(name, text)

    def run(self) -> None:
        try:
            reader = self.reader(self.light)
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
