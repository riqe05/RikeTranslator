"""Avisos de voz do próprio TeamSpeak ("microphone muted", "user joined your channel"): não são fala de ninguém."""
import re

DEVICE = (r"(?:the |your |o |seu )?(?:microphone|mic|sound|speakers?|headphones?|microfone|som)(?: (?:is|was|has been|foi))?"
          r" (?:muted|unmuted|activated|deactivated|enabled|disabled|resumed|on|off"
          r"|silenciado|ativado|activado|desativado|desactivado|retomado|ligado|desligado|mudo)")
VISITOR = (r"(?:a |the |o |um )?(?:users?|utilizador|usu[aá]rio)s? (?:was |were |foi |has |have )?(?:joined|left|entered|moved|"
           r"switched|kicked|banned|dropped|disconnected|connected|timed out|juntou-se|juntaram-se|junte-se|saiu|entrou|"
           r"desconectado|desligou-se|movido)\b.{0,30}?(?:channel|canal|server|servidor)")
CHANNEL = r"(?:channel|canal) (?:switched|changed|created|deleted|trocado|alterado|mudado)"
YOU = r"(?:you (?:were|have been)|voc[êe] foi) (?:moved|kicked|banned|movido|expulso|banido)\b.{0,30}"
ALWAYS = re.compile(rf"(?:{DEVICE}|{VISITOR}|{CHANNEL}|{YOU})")
# curtos demais: uma pessoa também pode dizer, então só valem quando ninguém está falando
ALONE = re.compile(r"(?:dis)?connected|connection lost|(?:des)?conectado|user (?:in|to) (?:your )?channel|"
                   r"utilizador no canal|hey,? wake up|insufficient permissions?")


def is_notice(text: str, name: str = "") -> bool:
    """`text` é a frase reconhecida ou a tradução; `name`, quem o TeamSpeak diz que estava falando."""
    parts = [p.strip(" ,;:\"'") for p in re.split(r"[.!?…]+", text.lower())]
    parts = [p for p in parts if p]
    return bool(parts) and all(ALWAYS.fullmatch(p) or (not name and ALONE.fullmatch(p)) for p in parts)
