"""O que a pessoa corrigiu à mão: a tradução de uma frase e o nick de alguém do chat do jogo."""
import json
import re
from difflib import SequenceMatcher
from pathlib import Path

from .config import HOME


def _key(text: str) -> str:
    """A mesma frase, sem ligar para maiúsculas, pontuação e espaços."""
    return re.sub(r"\s+", " ", re.sub(r"[^\w ]+", " ", text.lower())).strip()


class Corrections:
    def __init__(self, path: Path = HOME / "correcoes.json"):
        self.path = path
        self.phrases: dict = {}  # "tr>pt" -> {frase original: tradução certa}
        self.nicks: dict = {}  # número do jogador -> [[nick lido, nick certo]]
        try:
            saved = json.loads(path.read_text(encoding="utf-8"))
            self.phrases = {k: dict(v) for k, v in saved.get("frases", {}).items()}
            self.nicks = {k: [list(pair) for pair in v if len(pair) == 2] for k, v in saved.get("nicks", {}).items()}
        except FileNotFoundError:
            pass
        except (OSError, ValueError, AttributeError, TypeError) as e:
            print(f"[correções] {type(e).__name__}: {e}")
            try:
                path.replace(path.with_suffix(".estragado.json"))  # não apaga o que a pessoa escreveu
            except OSError:
                pass

    def _save(self) -> None:
        try:
            new = self.path.with_suffix(".tmp")
            new.write_text(json.dumps({"frases": self.phrases, "nicks": self.nicks}, ensure_ascii=False, indent=2),
                           encoding="utf-8")
            new.replace(self.path)
        except OSError as e:
            print(f"[correções] {e}")

    def phrase(self, text: str, source: str, target: str):
        return self.phrases.get(f"{source}>{target}", {}).get(_key(text))

    def set_phrase(self, text: str, source: str, target: str, right: str) -> None:
        """`right` vazio esquece a correção."""
        table = self.phrases.setdefault(f"{source}>{target}", {})
        if right:
            table[_key(text)] = right
        else:
            table.pop(_key(text), None)
        self._save()

    def nick(self, number: str, seen: str):
        """A leitura do nick varia, então basta ser parecida. Sem número (moderador), precisa ser quase igual."""
        best, right = 0.4 if number else 0.8, None
        for old, name in self.nicks.get(number, []):
            alike = SequenceMatcher(None, old.lower(), seen.lower()).ratio()
            if alike >= best:
                best, right = alike, name
        return right

    def set_nick(self, number: str, seen: str, right: str) -> None:
        current = self.nick(number, seen)
        pairs = [pair for pair in self.nicks.get(number, []) if pair[0] != seen and pair[1] != current]
        self.nicks[number] = pairs + ([[seen, right]] if right else [])
        self._save()
