"""Monta no máximo 3 linhas de legenda."""

MAX_LINES = 3


def key_color(background: str) -> str:
    """Cor quase igual ao fundo, que o Windows torna invisível na janela do texto."""
    return background[:5] + format(int(background[5:7], 16) ^ 1, "02x")


def is_light(color: str) -> bool:
    r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return 0.299 * r + 0.587 * g + 0.114 * b > 140


def darken(color: str) -> str:
    """Para o nome continuar legível em fundo claro."""
    return "#" + "".join(f"{int(int(color[i:i + 2], 16) * 0.45):02x}" for i in (1, 3, 5))


def wrap(text: str, first_width: int, width: int, measure) -> list:
    lines, current, limit = [], "", first_width
    for word in text.split():
        candidate = f"{current} {word}".strip()
        if current and measure(candidate) > limit:
            lines.append(current)
            current, limit = word, width
        else:
            current = candidate
    return lines + ([current] if current else [])


def layout(captions: list, width: int, measure, measure_name) -> list:
    """captions: [(nome, cor, texto, destaque)], da mais antiga para a mais nova.
    Devolve [(prefixo, cor, texto, destaque)]."""
    rows = []
    for name, color, text, marked in captions:
        prefix = f"{name}: " if name else ""
        parts = wrap(text, width - measure_name(prefix), width, measure)
        rows += [(prefix if i == 0 else "", color, part, marked) for i, part in enumerate(parts)]
    return rows[-MAX_LINES:]
