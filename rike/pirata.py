"""Dicionário pirata: abreviações de chat e ordens de batalha em inglês, espanhol e turco."""
import re

# abreviação -> forma por extenso, no mesmo idioma, para o tradutor entender
ABBREVIATIONS = {
    "en": {"u": "you", "ur": "your", "r": "are", "pls": "please", "plz": "please", "thx": "thanks", "ty": "thank you",
           "brb": "be right back", "omw": "on my way", "idk": "I don't know", "bro": "brother", "asap": "as soon as possible",
           "def": "defend", "atk": "attack", "w8": "wait", "cya": "see you"},
    "es": {"q": "que", "k": "que", "xq": "porque", "pq": "porque", "porq": "porque", "tb": "también", "tmb": "también",
           "bn": "bien", "dnd": "dónde", "pa": "para", "toy": "estoy", "ta": "está", "aki": "aquí", "grax": "gracias",
           "xfa": "por favor", "boen": "bien"},
    "tr": {"slm": "selam", "mrb": "merhaba", "nbr": "ne haber", "tmm": "tamam", "tm": "tamam", "tşk": "teşekkürler",
           "tsk": "teşekkürler", "kib": "kendine iyi bak", "bşy": "bir şey", "kank": "kanka", "arkdaslar": "arkadaşlar", "arkdaşlar": "arkadaşlar", "arkadaslar": "arkadaşlar", "knk": "kanka", "eywellah": "eyvallah", "eyw": "eyvallah", "gelyon": "geliyor musun"},
}

# mensagens inteiras com tradução fixa (só quando o app está em português)
PHRASES = {
    "en": {"gg": "Boa partida!", "gl": "Boa sorte!", "hf": "Divirta-se!", "gl hf": "Boa sorte e divirta-se!",
           "afk": "Estou ausente.", "wp": "Bem jogado!", "help": "Ajuda!", "help me": "Me ajude!", "attack": "Ataquem!",
           "fire": "Fogo!", "retreat": "Recuar!", "run": "Fujam!", "focus": "Foquem o mesmo alvo!", "go": "Vamos!",
           "nice": "Boa!", "noob": "Novato!", "sink him": "Afundem ele!", "need help": "Preciso de ajuda."},
    "es": {"ayuda": "Ajuda!", "ataquen": "Ataquem!", "fuego": "Fogo!", "huyan": "Fujam!", "vamos": "Vamos!",
           "buena": "Boa!", "gg": "Boa partida!", "hundanlo": "Afundem ele!", "retirada": "Recuar!"},
    "tr": {"sa": "A paz esteja convosco (oi)!", "as": "Oi! (resposta ao cumprimento)", "selam": "Oi!",
           "yardım": "Ajuda!", "yardim": "Ajuda!", "saldırın": "Ataquem!", "saldirin": "Ataquem!", "kaçın": "Fujam!",
           "kacin": "Fujam!", "ateş": "Fogo!", "batırın": "Afundem!", "batirin": "Afundem!", "gel": "Vem!",
           "gelin": "Venham!", "gg": "Boa partida!", "kolay gelsin": "Bom trabalho!", "evet": "Sim.", "hayır": "Não.", "hayir": "Não.", "tamam": "Certo.",
           "tmm": "Certo.", "kuzen": "Primo.", "reis": "Chefe.", "eyvallah": "Valeu!", "eywellah": "Valeu!",
           "eyvallah kuzen": "Valeu, primo!", "eywellah kuzen": "Valeu, primo!"},
}


def phrase(text: str, language: str):
    """Tradução pronta se a mensagem inteira for conhecida; senão None."""
    key = re.sub(r"[^\w ]+", "", text.lower()).strip()
    return PHRASES.get(language, {}).get(re.sub(r"\s+", " ", key))


def tidy_turkish(text: str) -> str:
    """Tudo em maiúsculas e letra repetida no fim ("GİTMEYİN", "herkess") atrapalham os tradutores."""
    letters = [c for c in text if c.isalpha()]
    if len(letters) > 6 and sum(c.isupper() for c in letters) > 0.7 * len(letters):
        # sem teclado turco, "GITMEYIN" quer dizer "gitmeyin": as outras vogais da palavra dizem qual é o i
        text = " ".join(w.replace("İ", "i").replace("I", "i" if re.search("[EİÖÜeiöü]", w) else "ı").lower()
                        for w in text.split())
    return re.sub(r"([bcçdfgğhjklmnprsştvyz])\1+\b", r"\1", text)


def expand(text: str, language: str) -> str:
    if language == "tr":
        text = tidy_turkish(text)
    table = ABBREVIATIONS.get(language, {})
    return re.sub(r"[^\W_]+(?:'\w+)?", lambda m: table.get(m.group().lower(), m.group()), text)


def known(text: str):
    """Idioma de uma frase curta do dicionário, para não errar a detecção."""
    key = re.sub(r"[^\w ]+", "", text.lower()).strip()
    matches = [code for code in PHRASES if key in PHRASES[code] or key in ABBREVIATIONS[code]]
    return matches[0] if matches else None
