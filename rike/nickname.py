"""O nick recortado da tela do jogo: aparece igual, com os símbolos, o negrito e os emojis."""
import numpy as np
from PIL import Image


def _runs(filled) -> list:
    """[(começo, fim)] dos trechos seguidos com alguma coisa."""
    edges = np.flatnonzero(np.diff(np.concatenate([[0], filled.astype(int), [0]])))
    return list(zip(edges[::2].tolist(), edges[1::2].tolist()))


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
        dots = _runs((alpha[:, begin:end] > 0.25).any(axis=1))
        if end - begin <= height * 0.2 and len(dots) == 2 and sum(b - a for a, b in dots) < height * 0.4:
            alpha[:, begin:] = 0  # os dois-pontos do fim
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
