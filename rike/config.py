"""Configurações, idiomas, dicionário e histórico."""
import json
import os
import re
import time
import unicodedata
from pathlib import Path

HOME = Path(os.environ.get("RIKE_DIR", Path.home() / ".rike-translator"))
HOME.mkdir(parents=True, exist_ok=True)

# nome na tela -> (código do Whisper, código do NLLB)
LANGUAGES = {
    "Turco": ("tr", "tur_Latn"), "Inglês": ("en", "eng_Latn"), "Russo": ("ru", "rus_Cyrl"),
    "Espanhol": ("es", "spa_Latn"), "Alemão": ("de", "deu_Latn"), "Polonês": ("pl", "pol_Latn"),
    "Árabe": ("ar", "arb_Arab"), "Francês": ("fr", "fra_Latn"), "Italiano": ("it", "ita_Latn"),
}
PORTUGUESE = ("pt", "por_Latn")
AUTO = "Automático"
DEFAULT = "Padrão"  # na aba Pessoas: usa o idioma de "Ouvir em"
BY_CODE = {code: (code, nllb) for code, nllb in [*LANGUAGES.values(), PORTUGUESE]}
COLORS = ["#5ec8ff", "#ffb454", "#7ee787", "#ff7b9c", "#c8a2ff", "#f2e266", "#4fe0c4", "#ff8f6b"]

DEFAULTS = {
    "language": "Turco", "engine": "offline", "api_key": "", "font_size": 17, "fade_seconds": 8,
    "overlay_x": None, "overlay_bottom": None, "overlay_width": 760, "ignored": [], "colors": {}, "above_all": True, "speed": "Equilibrada", "background": "#0c0d10", "transparency": 12, "background_transparency": 0,
    "ui_language": "pt", "chat": True, "chat_general": True, "chat_google": False, "popup": True, "tray": False, "wizard_done": False,
    "game_chat": False, "nick_pictures": True, "chat_region": None, "chat_numbered": False,
    "chat_history_only": False,
    "game_place": "junto",  # legenda do chat do jogo: junto, separado ou historico
    "game_overlay_x": None, "game_overlay_bottom": None, "game_overlay_width": 560,
    "split_live": False, "split_ratio": 0.5,
    "hotkeys": {},  # ação -> teclas, só das que a pessoa trocou
    "auto_start": False,  # inicia e para junto com o TeamSpeak
    "mark": False, "mark_words": "",  # destaca frases com estas palavras
    "light_mode": False, "people_languages": {},  # nome no TeamSpeak -> idioma, só de quem não usa o padrão
}


# "Redefinir" não mexe nestes: sem a chave o app para de funcionar
KEEP_ON_RESET = ("api_key", "ui_language", "wizard_done")


class Config(dict):
    def __init__(self, path: Path = HOME / "config.json"):
        super().__init__(json.loads(json.dumps(DEFAULTS)))
        self.path = path
        try:
            saved = json.loads(path.read_text(encoding="utf-8"))
            self.update({k: v for k, v in saved.items() if k in DEFAULTS})
            if saved.get("game_history_only") and "game_place" not in saved:  # opção da 2.1 à 3.1
                self["game_place"] = "historico"
        except (OSError, ValueError, AttributeError):
            pass

    def save(self) -> None:
        try:
            self.path.write_text(json.dumps(self, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError as e:
            print(f"[config] {e}")

    def reset(self) -> None:
        """Volta os ajustes ao padrão."""
        for key, value in json.loads(json.dumps(DEFAULTS)).items():
            if key not in KEEP_ON_RESET:
                self[key] = value
        self.save()

    def language_of(self, name: str) -> str:
        """Idioma escolhido para a pessoa (a primeira, se forem duas juntas) ou o geral."""
        chosen = self["people_languages"].get(name) or self["people_languages"].get(name.split(" + ")[0])
        return chosen if chosen in LANGUAGES or chosen == AUTO else self["language"]

    def color_for(self, name: str) -> str:
        if not name:
            return "#ffffff"
        if name not in self["colors"]:
            self["colors"][name] = COLORS[len(self["colors"]) % len(COLORS)]
            self.save()
        return self["colors"][name]


class Dictionary:
    """Arquivo "errado=certo", aplicado à tradução. Recarrega sozinho quando é salvo."""

    def __init__(self, path: Path = HOME / "dicionario.txt"):
        self.path, self._stamp, self._rules = path, None, []
        if not path.exists():
            path.write_text("# Uma correção por linha: errado=certo\n# Exemplo: foguete=rush\n", encoding="utf-8")

    def apply(self, text: str) -> str:
        try:
            stamp = self.path.stat().st_mtime_ns
            if stamp != self._stamp:
                lines = self.path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
                pairs = [line.split("=", 1) for line in lines if "=" in line and not line.startswith("#")]
                self._rules = [(re.compile(rf"(?<!\w){re.escape(a.strip())}(?!\w)", re.I), b.strip())
                               for a, b in pairs if a.strip()]
                self._stamp = stamp
        except OSError:
            return text
        for pattern, new in self._rules:
            text = pattern.sub(lambda _m: new, text)
        return text


def _plain(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower().replace("ı", "i"))
    return "".join(c for c in text if not unicodedata.combining(c))


def mentions(words: str, *texts) -> bool:
    """Algum texto tem uma das palavras (separadas por vírgula)? Não liga para acentos nem maiúsculas."""
    wanted = [_plain(w).strip() for w in words.split(",") if w.strip()]
    return any(re.search(rf"(?<!\w){re.escape(w)}(?!\w)", _plain(text)) for text in texts for w in wanted)


def save_history(name: str, text: str, folder: Path = HOME / "historico") -> str:
    folder.mkdir(parents=True, exist_ok=True)
    line = f"[{time.strftime('%H:%M:%S')}] {name + ': ' if name else ''}{text}"
    with open(folder / f"{time.strftime('%Y-%m-%d')}.txt", "a", encoding="utf-8") as f:
        f.write(line + "\n")
    return line
