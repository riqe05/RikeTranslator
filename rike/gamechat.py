"""Chat do jogo: lê uma área da tela, separa as mensagens novas e descobre o idioma de cada uma."""
import json
import re
import sys
import threading
import time
import unicodedata
from collections import Counter, deque
from difflib import SequenceMatcher, get_close_matches

from . import nickname
from .i18n import tr

# "389 | [SAS] Nome: mensagem"  (o número e a barra podem faltar quando há a tag)
HEADER = re.compile(r"^\s*(?:(\d{1,5})\s*[|¦Il!]?\s*(?=\[)|(\d{1,5})\s*[|¦]\s*|(?=\[[^\]]{1,8}\]))(.*)$")
# "MOD | Nome: mensagem": moderadores não têm número
STAFF = re.compile(r"^\s*([A-Z]{2,10})\s*[|¦]\s*([^:]{1,40}:.*)$")
# avisos da equipe, em vermelho: "ADM | Nome: aviso" ou só "ADM | aviso"; a barra e uma letra podem se perder na leitura
TAGS = ("ADM", "ADMIN", "MOD", "SMOD")
TAG = re.compile(r"^\W*(ADMIN|SMOD|ADM|MOD|DM)\s*[|¦]?\s*(.*)$")
# "[Anúncio da aliança] Nome [CLÃ]: mensagem", todo em verde e sem número; o jogo pode estar em outro idioma
NOTICE = re.compile(r"^\W{0,3}(?=[^\]]{9})([^\]:|\d]{0,30}?(?:an[uú]n[cç]|announ|duyuru|aviso|alian[cçz]|allian|ittifak)[^\]:]{0,30})\]\s*([^:]{1,40}):\s*(.*)$", re.I)
ANNOUNCED = "[Anúncio] "  # começo do nome nas mensagens que são anúncio
WHISPER = re.compile(r"^\W*whis\w{2,5}(?:[\s|¦:]|[Il!](?=[\s|¦]*\d))*(?:(?:from|to)\b[\s|¦:]*)?", re.I)  # mensagem privada do jogo
SYSTEM = re.compile(r"\bbanned for \S+ by system\b", re.I)  # aviso automático, não é fala de ninguém
LINK = re.compile(r"\bhttp?s?\s*:?\s*//\S*", re.I)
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


def whole_lines(boxes) -> list:
    """boxes: (x, y_topo, y_base, x_fim, texto). O leitor às vezes parte uma linha em pedaços: junta de novo."""
    groups: list = []
    for box in sorted(boxes, key=lambda b: (b[1] + b[2]) / 2):
        if groups and (box[1] + box[2]) / 2 < groups[-1][0][2] - (groups[-1][0][2] - groups[-1][0][1]) * 0.25:
            groups[-1].append(box)
        else:
            groups.append([box])
    out = []
    for group in groups:
        group.sort(key=lambda b: b[0])
        xs, tops, bottoms, ends, texts = zip(*group)
        out.append((min(xs), min(tops), max(bottoms), max(ends), " ".join(texts)))
    return out


# letras de enfeite -> a letra que elas imitam
FANCY = str.maketrans("βΒĐƉΣΞΛλØøŁłЯИŦĦÐΦΔσιατυνηия", "BBDDEEΛΛOoLlRNTHDOAoiatuvnnr")
CLANS = {"2Λ2": "ƧΛƧ", "22": "ƧΛƧ", "2A2": "ƧΛƧ"}  # letras espelhadas que o leitor lê como números
KEEP = "çÇğĞıİöÖşŞüÜñÑãÃõÕ"


def clean_name(name: str) -> str:
    """Tira símbolos e troca letras de enfeite por letras comuns: βŁ -> BL, CØRSAN -> CORSAN."""
    name = unicodedata.normalize("NFKC", re.sub("[™®©]", "", name)).translate(FANCY)
    name = "".join(c if c in KEEP else "".join(p for p in unicodedata.normalize("NFKD", c)
                                               if not unicodedata.combining(p)) for c in name)
    name = re.sub(r"\[\s*\]", " ", re.sub(r"[^\w\[\] ]+", " ", name))
    name = re.sub(r"(?<=\S)\s*\[\w?\s*(?:\]\w?)?$", "", name.strip())  # enfeite de patente: 80[C★]
    if len(re.findall(r"[A-Za-z]", name)) >= 3:  # ideogramas só de enfeite em volta de um nome comum
        name = re.sub(r"[\u3040-\u30ff\u4e00-\u9fff]", " ", name)
    return re.sub(r"\s+", " ", name).strip()[:28]


def has_headers(lines: list) -> bool:
    return any(HEADER.match(line) or STAFF.match(line) or NOTICE.match(line) for line in lines)


def has_numbers(lines: list) -> bool:
    """Tem alguma linha "número | nome:" ou anúncio? Só o chat do jogo é assim; outras janelas não."""
    return any(NOTICE.match(line) or ((found := HEADER.match(line)) and (found.group(1) or found.group(2)))
               for line in lines)


def parse(lines: list, known=()) -> list:
    """Linhas -> (número, nome, mensagem). Linhas sem cabeçalho continuam a mensagem de cima.
    `known`: números de jogadores já vistos."""
    has_header = has_headers(lines)
    out: list = []
    current = None
    for line in lines:
        line = line.strip()
        if SYSTEM.search(line) and not HEADER.match(line):
            current = None
            continue
        if (private := WHISPER.match(line)) and HEADER.match(line[private.end():]):
            line = line[private.end():]
        header, staff = HEADER.match(line), STAFF.match(line)
        if notice := NOTICE.match(line):
            name = re.sub(r"\s*\[[^\]]{0,8}\]?\s*$", "", notice.group(2))
            current = ["", ANNOUNCED + clean_name(name), notice.group(3).strip()]
            out.append(current)
        elif staff:
            tag, (name, _colon, text) = staff.group(1), staff.group(2).partition(":")
            tag = "" if tag == "WHISPER" else (get_close_matches(tag, TAGS, 1, 0.75) or [tag])[0]
            current = ["", f"{tag} {clean_name(name)}".strip(), text.strip()]
            out.append(current)
        elif header:
            number, rest = header.group(1) or header.group(2) or "", header.group(3)
            name, colon, text = rest.partition(":")
            current = ["" if number == "0" else number, clean_name(name), text.strip()] if colon else None
            if current:
                out.append(current)
        elif not has_header:  # chat sem número nem tag: "Nome: mensagem"
            name, colon, text = line.partition(":")
            out.append(["", clean_name(name), text.strip()] if colon else ["", "", line])
        elif (glued := re.match(r"\W*(\d{2,5})\W{0,2}[^\W\d]", line)) and glued.group(1) in known:
            current = None  # outro jogador, lido grudado: "389Nomemensagem"
        elif current and line:
            current[2] = f"{current[2]} {line}".strip()
    return [(number, name, re.sub(r"\s+", " ", LINK.sub(" ", text)).strip()) for number, name, text in out]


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

    def __init__(self, corrections=None, path=None):
        """`path`: onde guardar as leituras. O número de cada jogador não muda de um dia para o outro, então o
        apelido já sai certo na primeira mensagem do dia seguinte."""
        self.path = path
        self.corrections = corrections  # nicks que a pessoa corrigiu à mão
        self.shown: dict = {}  # nome mostrado -> (número, nick lido), para poder corrigir
        self.people: dict = {}  # número -> [leituras de cada pessoa]
        self.tags: Counter = Counter()
        self.fixed: dict = {}  # nome já mostrado de cada pessoa: não fica mudando na tela
        self._load()

    def _load(self) -> None:
        if not self.path:
            return
        try:
            for number, groups in json.loads(self.path.read_text(encoding="utf-8")).items():
                self.people[number] = [deque(((str(tag), str(nick)) for tag, nick, times in group for _ in range(times)),
                                             maxlen=40) for group in groups if group]
        except FileNotFoundError:
            return
        except (OSError, ValueError, TypeError, AttributeError) as e:
            print(f"[nicks] {type(e).__name__}: {e}")
            self.people = {}
        for groups in self.people.values():
            self.tags.update(tag for readings in groups for tag, _nick in readings if tag)

    def save(self) -> None:
        if not self.path:
            return
        recent = list(self.people.items())[-500:]
        # leituras repetidas pesam no máximo 6: um apelido trocado aparece logo no outro dia
        data = {number: [[[tag, nick, min(6, times)] for (tag, nick), times in Counter(readings).most_common(4)]
                         for readings in groups[-3:] if len(readings) > 2] for number, groups in recent}
        data = {number: groups for number, groups in data.items() if groups}  # leitura solta pode ser engano
        try:
            self.path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        except OSError as e:
            print(f"[nicks] {e}")

    @staticmethod
    def split(name: str) -> tuple:
        found = re.match(r"^\[?\s*(\w{1,6})\s*\]\s*(.*)$", name)
        if not found:
            return "", Names.undress(name.strip("[] "))
        tag = found.group(1)
        tag = CLANS.get(tag) or (tag.upper().replace("0", "O") if re.search(r"[^\W\d_]", tag) else tag)
        nick = re.sub(r"^\[?[^\[\]]{0,6}\]\s*(?=\w)", "", found.group(2))  # sobra de um segundo enfeite: "N X] RAPTO"
        return tag, Names.undress(nick)

    @staticmethod
    def undress(nick: str) -> str:
        """O 乂 dos dois lados do nome é lido como X."""
        return re.sub(r"^X([^\Wa-z_].{2,}?)X(\d*)$", r"\1\2", nick)

    @staticmethod
    def unreadable(nick: str) -> bool:
        return len(re.findall(r"[^\W\d_]", nick)) < 2

    @staticmethod
    def core(nick: str) -> str:
        """Sem o X que pode ser enfeite na ponta."""
        return re.sub(r"^X(?=\w{3})|(?<=\w{3}) ?X$", "", re.sub(r"^X(?=\w{3})", "", nick))

    def see(self, number: str, name: str) -> None:
        tag, nick = self.split(name)
        if not number or not nick:
            return
        if tag:
            self.tags[tag] += 1
        groups = self.people.setdefault(number, [])
        if groups and self.unreadable(nick):
            return  # sobrou só um pedaço, como "54": não diz quem é
        for readings in groups:
            if max(_alike(nick, other) for _tag, other in readings) >= 0.4:
                readings.append((tag, nick))
                return
        groups.append(deque([(tag, nick)], maxlen=40))

    def real_number(self, number: str, name: str) -> str:
        """Às vezes a barra é lida como 1: "3891" é o 389. Só vale se o nick também for o do 389."""
        shorter = number[:-1]
        if not number.endswith("1") or not shorter or number in self.people or shorter not in self.people:
            return number
        nick = self.split(name)[1]
        same = any(_alike(nick, other) >= 0.6 for readings in self.people[shorter] for _tag, other in readings)
        return shorter if same else number

    def number_of(self, name: str) -> str:
        """Número de quem tem este nick, quando o da linha não deu para ler."""
        nick, found = self.split(name)[1], []
        if self.unreadable(nick):
            return ""
        for number, groups in self.people.items():
            found.append((max((_alike(nick, other) for readings in groups for _tag, other in readings), default=0), number))
        score, number = max(found, default=(0, ""))
        return number if score >= 0.75 else ""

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
            nobody = number and len(re.findall(r"\w", nick)) < 2  # só símbolos e emojis
            return (tr("Jogador {n}", n=number) if nobody else name), name
        if self.unreadable(nick):
            readings = max(groups, key=len)
        else:
            readings = max(groups, key=lambda r: max(_alike(nick, other) for _tag, other in r))
        cores = Counter(self.core(other) for other in {other for _tag, other in readings})
        # "XANA", "ANAX" e "ANA" são a mesma pessoa, e o X é enfeite; um "MAX" que é sempre "MAX" fica como está
        nicks = Counter(self.core(other) if cores[self.core(other)] > 1 else other for _tag, other in readings)
        # a que mais se parece com todas as outras; no empate, a mais completa
        nick = max(nicks, key=lambda n: sum(k * _alike(n, o) for o, k in nicks.items()) / len(readings) + 0.02 * len(n))
        shown = self.fixed.get(id(readings), "")
        better = len(nick) > len(shown) and nicks[nick] >= max(2, nicks[shown] / 2)  # mais completo e confirmado
        if not shown or better or (nick != shown and nick == self.core(shown)):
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


def check(image, reader) -> dict:
    """Confere uma área recém-marcada: o que deu para ler e se ela corta as linhas."""
    import numpy as np
    lines = reader.lines(image)
    messages = parse(lines)
    ink = nickname.on_black(np.asarray(image.convert("RGB"))).max(axis=2) > 95

    def cut(edge) -> bool:
        """Letras encostadas na borda em pelo menos duas linhas."""
        rows = edge.any(axis=1)
        runs = nickname._runs(rows)
        return bool(2 <= sum(end - begin <= max(8, reader.unit) for begin, end in runs) and rows.mean() < 0.8)

    steps = sorted(b - a for a, b in zip(reader.middles, reader.middles[1:]))
    step = steps[len(steps) // 2] if steps else reader.unit  # distância comum entre uma linha e a de baixo
    return {"messages": [(name, text) for _number, name, text in messages if text], "numbered": has_numbers(lines),
            "rows": int(image.height / step) if step else 0,
            "left": cut(ink[:, :1]), "right": cut(ink[:, -1:])}


class Memory:
    """Lembra o que já foi mostrado. A leitura varia um pouco de uma vez para outra."""

    def __init__(self):
        self.seen: deque = deque(maxlen=80)
        self.first = True

    def knows(self, number: str, text: str) -> bool:
        key = _key(text)
        return any((n == number or len(key) > 14) and same_message(k, key) for n, k in self.seen)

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
        self.pictures: dict = {}  # (número, nome lido) -> recorte do nick, da última leitura
        self.picture = None
        self.heights: deque = deque(maxlen=60)  # altura das últimas linhas lidas
        self.unit = 0.0
        self.middles: list = []  # altura do meio de cada linha
        self.open_end = False  # a última mensagem pode continuar abaixo da área?

    def lines(self, image) -> list:
        import numpy as np
        pixels = nickname.on_black(np.asarray(image.convert("RGB")))
        result = self.ocr(pixels[:, :, ::-1].copy(), use_det=True, use_cls=False, use_rec=True)
        if getattr(result, "boxes", None) is None or result.txts is None:
            return []
        boxes = [(b[:, 0].min(), b[:, 1].min(), b[:, 1].max(), b[:, 0].max(), t)
                 for b, t in zip(result.boxes, result.txts)]
        self.pictures, lines, self.open_end = {}, [], False
        whole = whole_lines(boxes)
        self.middles = [float(top + bottom) / 2 for _x, top, bottom, _right, _text in whole]
        self.heights.extend(float(bottom - top) for _x, top, bottom, _right, _text in whole)
        self.unit = sorted(self.heights)[len(self.heights) // 2] if self.heights else 0
        for x, top, bottom, right, text in whole:
            at_edge = top <= 2 or bottom >= pixels.shape[0] - 2
            # letra comprida e sem espaço para outra linha embaixo: talvez falte o resto
            self.open_end = bottom > pixels.shape[0] - self.unit * 1.5 and right > pixels.shape[1] * 0.8
            if at_edge and len(self.heights) > 3 and bottom - top < self.unit * 0.72:
                self.open_end = bottom >= pixels.shape[0] - 2
                continue  # linha cortada ao meio pela borda da área: o texto sai errado
            self.picture = None
            line = self._only_message(pixels, x, top, bottom, right, text)
            if not line:
                continue
            if self.picture and (found := parse([line])):
                self.pictures[found[0][:2]] = self.picture
            lines.append((float(x), float(top), float(bottom), line))
        return join_lines(lines)

    def _only_message(self, pixels, x, top, bottom, right, text: str) -> str:
        """O apelido é colorido (amarelo; azul ou vermelho nos moderadores) e a mensagem é branca:
        a cor diz onde um acaba e a outra começa."""
        x, top, bottom, right = max(0, int(x)), max(0, int(top)), int(bottom) + 1, int(right) + 1
        line = pixels[top:bottom, x:right].astype(int)
        if NOTICE.match(text):  # a linha inteira é verde: a cor não separa nada
            self.picture = nickname.announced(line, self.unit)
            return text
        height = bottom - top
        strong = line.max(axis=2)
        colored = (strong - line.min(axis=2) > 60) & (strong > 110)
        columns = [int(c) for c in colored.any(axis=0).nonzero()[0]]
        # o apelido vai até o primeiro trecho branco comprido; nicks citados na mensagem ficam nela
        name_columns = columns[:1]
        for column in columns[1:]:
            gap = column - name_columns[-1]
            if gap > height * 0.4 and len(name_columns) < 5:  # um ponto colorido do fundo, antes do nick
                name_columns = [column]
                continue
            if gap > height * 2:
                break
            if gap > height * 0.55:  # letras brancas no meio: a mensagem já começou, e a cor é do fundo do jogo
                between = slice(name_columns[-1] + 1, column)
                if int(((strong[:, between] > 150) & ~colored[:, between]).any(axis=0).sum()) >= 4:
                    break
            name_columns.append(column)
        has_name = len(name_columns) >= 10

        gold = colored & (line[..., 0] - line[..., 2] > 45) & (line[..., 1] > line[..., 0] * 0.55)
        golden = has_name and int(gold[:, name_columns].any(axis=0).sum()) >= len(name_columns) * 0.6
        if has_name and (name_columns[0] > height * 0.4 or golden) and name_columns[0] < height * 6:
            if player := self._player(pixels, x, top, bottom, right, text, name_columns[0], name_columns[-1]):
                return player
        at_start = has_name and name_columns[0] < height * 0.5 and self._staff_color(line, colored, name_columns)
        if at_start and (private := WHISPER.match(text)):  # o resto é como uma linha comum
            text = text[private.end():]
            if not HEADER.match(text):
                text = f"WHISPER | {text}"
        elif at_start and (tag := TAG.match(text)):
            if name_columns[-1] - name_columns[0] < height * 2.6:  # só a sigla é colorida: aviso sem nome
                begin = x + name_columns[-1] + 1
                message = self._read(pixels, begin, top, bottom, right).lstrip("|¦ ") if right - begin >= 12 else ""
                message = message or tag.group(2)
                return f"{tag.group(1)} | ·: {message}"
            text = f"{tag.group(1)} | {tag.group(2)}"
        header, staff = HEADER.match(text), STAFF.match(text)
        if not header and not staff:
            if has_name and height * 0.4 < name_columns[0] < height * 4 and re.match(r"\W*\d{2,5}", text):
                loose = re.match(r"\W*(\d{2,5})\s+(\D[^:]*:.*)$", text)
                if not loose:
                    return ""  # é outro jogador, mas não deu para separar: melhor esperar a próxima leitura
            if not has_name or ":" not in text:
                return text
            loose = re.match(r"^\s*(\d{1,5})\s+(\D.*)$", text)
            if loose and name_columns[0] < height * 4:  # a barra depois do número não foi lida
                text = f"{loose.group(1)} | {loose.group(2)}"
            else:
                return text
            header, staff = HEADER.match(text), STAFF.match(text)
        if not has_name or not (header or staff):  # outro esquema de cores: vale só o ":"
            return text
        self.picture = nickname.cut(pixels[max(0, top - 1):bottom + 1, x + max(0, name_columns[0] - 1):x + name_columns[-1] + 2],
                                    self.unit)
        start = x + name_columns[-1] + 1
        if right - start < 12:
            return text
        message = self._read(pixels, start, top, bottom, right)
        before, colon, after = message.partition(":")
        message = (after if colon and len(before) <= 4 else message).strip()
        whole = (header.group(3) if header else staff.group(2)).split(":")
        if len(whole) == 2 and len(whole[1].strip()) > len(message) + 3:  # o recorte perdeu a primeira palavra
            message = whole[1].strip()
        if staff:
            return f"{staff.group(1)} | {staff.group(2).partition(':')[0]}: {message}"
        number, rest = header.group(1) or header.group(2) or "", header.group(3)
        name = rest.partition(":")[0]
        if ":" not in rest:  # sem ":" na leitura, a mensagem ficou grudada no apelido
            name = name[:max(3, len(name) - len(message))]
        return f"{number} | {name}: {message}" if number else f"{name}: {message}"

    def _player(self, pixels, x, top, bottom, right, text: str, first: int, last: int) -> str:
        """Linha de um jogador, separada pelo desenho: com emojis no nick, o leitor perde a barra e os dois-pontos."""
        start, end, message_at = nickname.borders(pixels[top:bottom, x:right], first, last)
        if message_at == last + 1 and ":" not in text and not re.match(r"\W*\d", text):
            return ""  # sem os dois-pontos em lugar nenhum, a cor não é de um nick
        header = HEADER.match(text)
        if header and (header.group(1) or header.group(2)) and ":" in header.group(3):
            number, (name, _colon, after) = header.group(1) or header.group(2), header.group(3).partition(":")
        else:
            number = "".join(re.findall(r"\d", self._read(pixels, x, top, bottom, x + start))) if start >= 8 else ""
            number = number[:5] or re.match(r"\W*(\d{0,5})", text).group(1)
            name, after = self._read(pixels, x + first, top, bottom, x + min(end, last + 1)).strip(" :"), ""
        number = number or "0"  # não deu para ler: o nome diz quem é
        self.picture = nickname.cut(pixels[max(0, top - 1):bottom + 1, x + start:x + end], self.unit)
        message = self._read(pixels, x + message_at + 1, top, bottom, right).strip() if right - x - message_at >= 8 else ""
        if ":" not in after and len(after.strip()) > len(message) + 3:  # o recorte perdeu a primeira palavra
            message = after.strip()
        return f"{number} | {name.replace(':', '') or '·'}: {message}"

    def _read(self, pixels, left, top, bottom, right) -> str:
        found = self.ocr(pixels[top:bottom, left:right][:, :, ::-1].copy(), use_det=False, use_cls=False, use_rec=True)
        return (found.txts or [""])[0]

    @staticmethod
    def _staff_color(line, colored, columns) -> bool:
        """Azul ou vermelho, e não o amarelo dos jogadores."""
        part = line[:, columns[0]:columns[-1] + 1][colored[:, columns[0]:columns[-1] + 1]]
        red, green, blue = part.mean(axis=0)
        return blue > red + 40 or red > green * 2


def owners(region, columns=16, rows=16) -> list:
    """Janela que está em cada pedaço da área, linha por linha (Windows)."""
    import ctypes
    from ctypes import wintypes
    user = ctypes.WinDLL("user32")
    user.WindowFromPoint.argtypes, user.WindowFromPoint.restype = [wintypes.POINT], wintypes.HWND
    user.GetAncestor.argtypes, user.GetAncestor.restype = [wintypes.HWND, wintypes.UINT], wintypes.HWND
    x, y, w, h = region
    return [[user.GetAncestor(user.WindowFromPoint(wintypes.POINT(int(x + (c + 0.5) * w / columns),
                                                                  int(y + (r + 0.5) * h / rows))), 2)
             for c in range(columns)] for r in range(rows)]


def hide_others(image, windows: list):
    """Apaga da imagem os pedaços de outras janelas que cobrem o chat, para o texto delas não entrar nas mensagens."""
    main = Counter(window for row in windows for window in row).most_common(1)[0][0]
    tall, wide = image.height / len(windows), image.width / len(windows[0])
    for r, row in enumerate(windows):
        for c, window in enumerate(row):
            if window != main:  # com uma folga, porque a borda da janela cai no meio de um pedaço
                image.paste((0, 0, 0), (max(0, int((c - 0.5) * wide)), max(0, int((r - 0.5) * tall)),
                                        min(image.width, int((c + 1.5) * wide)), min(image.height, int((r + 1.5) * tall))))
    return image


def grab(region):
    from PIL import ImageGrab
    x, y, w, h = region
    if sys.platform != "win32":
        return ImageGrab.grab(bbox=(x, y, x + w, y + h))
    windows = owners(region)
    return hide_others(ImageGrab.grab(bbox=(x, y, x + w, y + h), all_screens=True).convert("RGB"), windows)


class GameChat(threading.Thread):
    def __init__(self, region, on_message, on_error, reader=Reader, capture=grab, light=False,
                 numbered=False, on_numbered=lambda: None, corrections=None,
                 nicks=None, on_seen=lambda seen: None):
        super().__init__(daemon=True, name="chat-do-jogo")
        self.region, self.on_message, self.on_error = region, on_message, on_error
        self.reader, self.capture, self.light, self.every = reader, capture, light, 3.0 if light else 1.2
        self.memory, self.names = Memory(), Names(corrections, nicks)
        self.numbered, self.on_numbered = numbered, on_numbered  # este chat tem "número | nome:"?
        self.halted = threading.Event()
        self.last = None
        self.on_seen, self.seen, self.seen_at = on_seen, None, time.monotonic()  # o chat está à vista?
        self.held = None  # (número, texto, desde quando, nome): última mensagem, que talvez ainda não esteja inteira
        self.cuts: dict = {}  # número (ou nome) -> últimos recortes do nick
        self.pictures: dict = {}  # nome mostrado -> recorte do nick

    def stop(self) -> None:
        self.halted.set()

    def step(self, reader) -> None:
        image = self.capture(self.region())
        stamp = image.convert("L").tobytes()
        if stamp == self.last:  # nada mudou na tela: não gasta processador
            if self.seen:
                self.seen_at = time.monotonic()
            self._notice(bool(self.seen))
            if not self.held or time.monotonic() - self.held[2] < self.PATIENCE:
                return
        self.last = stamp
        lines = reader.lines(image)
        if has_numbers(lines):
            if not self.numbered:
                self.numbered = True
                self.on_numbered()
        elif self.numbered:  # não é o chat: outra janela está na frente do jogo
            self._notice(False)
            return
        self.seen_at = time.monotonic()
        self._notice(True)
        messages = parse(lines, self.names.people)
        for number, name, _text in messages:
            if self.names.real_number(number, name) == number:
                self.names.see(number, name)
        found, shown = getattr(reader, "pictures", {}), []
        for number, name, text in messages:
            number = self.names.real_number(number, name)
            number = number or ("" if name.split(" ")[0] in TAGS or name.startswith(ANNOUNCED) else self.names.number_of(name))
            best = self.names.best(number, name)
            shown.append((number, best, text))
            self._keep_picture(number, best, found.get((number, name)) or found.get(("", name)))
        self._hold(shown, getattr(reader, "open_end", False))
        for name, text in self.memory.new(shown):
            if not self.halted.is_set():
                self.on_message(name, text)

    PATIENCE = 3.0  # s esperando o resto de uma mensagem comprida

    def _hold(self, shown: list, open_end: bool) -> None:
        """Tira da lista a última mensagem enquanto ela pode estar pela metade: traduzir meia frase dá errado."""
        held, self.held = self.held, None
        if held and not any(n == held[0] and same_message(_key(held[1])[:20], _key(t)[:20]) for n, _name, t in shown):
            shown.insert(0, (held[0], held[3], held[1]))  # subiu antes de aparecer inteira: vale o que deu para ler
        if not shown or not open_end or self.memory.first or self.memory.knows(shown[-1][0], shown[-1][2]):
            return
        number, name, text = shown[-1]
        now = time.monotonic()
        since = held[2] if held and held[0] == number and same_message(_key(held[1])[:20], _key(text)[:20]) else now
        if now - since < self.PATIENCE:
            self.held = number, text, since, name
            shown.pop()

    def _notice(self, seen: bool) -> None:
        """Avisa quando o chat some da área por mais de 8 s: o que passar nesse tempo não dá para ler."""
        if seen != self.seen and (seen or time.monotonic() - self.seen_at > 8):
            self.seen = seen
            self.on_seen(seen)

    def _keep_picture(self, number: str, name: str, picture) -> None:
        """Um recorte pode sair cortado ou com sobra: vale o de largura do meio entre os últimos."""
        cuts = self.cuts.setdefault((number, name), deque(maxlen=7))
        if picture:
            cuts.append(picture)
        if cuts:
            self.pictures[name] = sorted(cuts, key=lambda p: p.width / p.height)[len(cuts) // 2]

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
        self.names.save()
