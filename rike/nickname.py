"""O nick recortado da tela do jogo: aparece igual, com os símbolos, o negrito e os emojis."""
import numpy as np
from PIL import Image, ImageFilter


def _runs(filled) -> list:
    """[(começo, fim)] dos trechos seguidos com alguma coisa."""
    edges = np.flatnonzero(np.diff(np.concatenate([[0], filled.astype(int), [0]])))
    return list(zip(edges[::2].tolist(), edges[1::2].tolist()))


def on_black(pixels):
    """Apaga o jogo que aparece atrás do chat (mar, areia) e deixa só as letras. `pixels`: (altura, largura, RGB)."""
    values = pixels.astype(float)
    strong = values.max(axis=2)
    if np.median(strong) < 45 and np.percentile(strong, 70) < 70:
        return pixels  # fundo já é escuro
    # no mar quase não há vermelho, e as letras brancas, amarelas, cinzas e vermelhas têm bastante
    sea = np.median(values[..., 2] - values[..., 0]) > 12
    light = values[..., 0] if sea else strong
    around = Image.fromarray(light.astype("uint8")).filter(ImageFilter.MedianFilter(21))
    if sea:  # a água deixa a letra branca azulada, e ela passaria por colorida
        values[..., 1:] = np.minimum(values[..., 1:], values[..., :1])
    alpha = np.clip((light - np.asarray(around, float) - 14) / 60, 0, 1)
    return np.clip(values * alpha[..., None], 0, 255).astype("uint8")


def is_colon(mark, height: float) -> bool:
    """`mark`: onde há tinta (altura, largura) numa coluna de letras. São dois pontinhos um em cima do outro?"""
    dots = _runs(mark.any(axis=1))
    return mark.shape[1] <= height * 0.2 and len(dots) == 2 and sum(b - a for a, b in dots) < height * 0.4


def borders(line, first: int, last: int) -> tuple:
    """Em "número | nick: mensagem", com o nick colorido de `first` a `last`: (onde ele começa, onde acaba, onde começa
    a mensagem). Emojis brancos nas pontas fazem parte do nick."""
    height = line.shape[0]
    strong = line.max(axis=2)
    ink = strong > 95
    columns = _runs(ink.any(axis=0))
    # a barra é cinza e fraca, mas é a coluna alta que está mais sozinha antes do nick
    tall = np.pad((strong[:, :max(1, first - 1)] > 65).sum(axis=0).astype(float), 4)
    alone = [tall[c] - (tall[c - 4:c - 1].sum() + tall[c + 2:c + 5].sum()) / 6 for c in range(4, len(tall) - 4)]
    bar = int(np.argmax(alone))
    if alone[bar] < height * 0.45 or first - bar > height * 1.8:
        # a barra sumiu no fundo: o nick começa nas letras e emojis claros encostados no colorido
        start = first
        for begin, end in reversed([c for c in columns if c[0] < first]):
            if start - end > height * 0.45 or strong[:, begin:end].max() < 175:
                break
            start = begin
    else:
        start = next((begin for begin, _end in columns if begin > bar + 1), first)
        start = min(start, first)
    inside = [c for c in columns if c[0] >= start and c[0] <= last]
    if len(inside) > 1 and is_colon(ink[:, inside[-1][0]:inside[-1][1]], height):
        return start, inside[-1][0], inside[-1][1]
    for begin, end in [c for c in columns if c[0] > last]:
        if begin - last > height * 1.7:  # longe demais: esses dois-pontos já são da mensagem
            break
        if is_colon(ink[:, begin:end], height):
            return start, begin, end
    return start, last + 1, last + 1


def announced(line, unit: float = 0):
    """Nick de um anúncio, "[Anúncio da aliança] nick [CLÃ]: mensagem": fica entre os dois espaços maiores."""
    height = line.shape[0]
    columns = _runs((line.max(axis=2) > 95).any(axis=0))
    wide = [(a[1], b[0]) for a, b in zip(columns, columns[1:]) if b[0] - a[1] >= height * 0.22]
    if len(wide) < 2 or wide[1][0] - wide[0][1] < height * 0.5:
        return None
    picture = cut(line[:, max(0, wide[0][1] - 1):wide[1][0] + 1], unit)
    if picture:
        picture.info["nick"] = 0  # não tem sigla na frente
    return picture


def cut(line, unit: float = 0):
    """`line`: pontos (altura, largura, RGB) só com o nick; `unit`: altura comum das linhas deste chat.
    Devolve a imagem com fundo transparente, ou None."""
    height = line.shape[0]
    strong = line.max(axis=2).astype(float)
    alpha = np.clip((strong - 75) / 110, 0, 1) ** 0.65  # letra fina fica mais fácil de ler
    rows = _runs((alpha > 0.25).any(axis=1))
    for begin, end in rows if len(rows) > 1 else []:  # pontas das letras da linha de cima e da de baixo
        if end - begin <= 4 and (begin <= 1 or end >= height - 1):
            alpha[begin:end] = 0
    columns = _runs((alpha > 0.25).any(axis=0))
    if len(columns) > 1:
        begin, end = columns[-1]
        if is_colon(alpha[:, begin:end] > 0.25, height):  # os do fim do nick
            alpha[:, begin:] = 0
            columns.pop()
    if not columns or columns[-1][1] - columns[0][0] < height * 0.5:
        return None
    left, right = columns[0][0], columns[-1][1]
    color = np.clip(line / np.maximum(strong, 1)[..., None] * 255, 0, 255)
    inked = np.flatnonzero((alpha > 0.25).any(axis=1))
    picture = Image.fromarray(np.dstack([color, alpha * 255]).astype("uint8")[inked[0]:inked[-1] + 1, left:right])
    picture.info["unit"] = unit or height  # a letra tem o mesmo tamanho em todas as linhas, e o recorte não
    # onde o nick começa, depois da sigla do clã
    gaps = [b[0] - left for a, b in zip(columns, columns[1:]) if b[0] - a[1] >= height * 0.2]
    picture.info["nick"] = gaps[0] if gaps and gaps[0] < height * 4 else 0
    return picture


def fit(picture, height: int, width: int = 0, tag: bool = True, dark: bool = False):
    """Imagem para uma linha de texto com `height` de altura; `tag` falso tira a sigla do clã, `dark` escurece para fundo claro."""
    if not tag and picture.info.get("nick"):
        unit = picture.info["unit"]
        picture = picture.crop((picture.info["nick"], 0, picture.width, picture.height))
        picture.info["unit"] = unit
    scale = height / picture.info["unit"]
    if width:
        scale = min(scale, width / picture.width)
    picture = picture.resize((max(1, round(picture.width * scale)), max(1, round(picture.height * scale))), Image.LANCZOS)
    if dark:
        *rgb, alpha = picture.split()
        picture = Image.merge("RGBA", [band.point(lambda v: int(v * 0.45)) for band in rgb] + [alpha])
    return picture
