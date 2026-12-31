"""Regras sem janela: TeamSpeak falso, chat, pipeline, log, versão e idiomas."""
import ast, os, pathlib, socket, sys, tempfile, threading, time
os.environ["RIKE_DIR"] = tempfile.mkdtemp()
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import numpy as np
from rike import i18n, logs, update
from rike.ts3 import TS3Query, Speakers, plain
from rike.audio import Segmenter, BLOCK
from rike.config import Config, DEFAULTS
from rike.engine import Translator
from rike.pipeline import Pipeline
from rike.wizard import test_key

server = socket.create_server(("127.0.0.1", 0)); port = server.getsockname()[1]; got = []
def serve(ok=True):
    c, _ = server.accept()
    c.sendall(b"TS3 Client\n\rselected schandlerid=1\n\r")
    for line in c.makefile("r"):
        line = line.strip(); got.append(line)
        if line.startswith("auth"): c.sendall(b"error id=0 msg=ok\n\r" if ok else b"error id=1538 msg=invalid\n\r")
        elif line == "whoami": c.sendall(b"clid=1 cid=2\n\rerror id=0 msg=ok\n\r")
        elif line == "clientlist":
            c.sendall(b"clid=1 client_nickname=Rike client_type=0|clid=5 client_nickname=Mehmet client_type=0|clid=8 client_nickname=Robo client_type=1\n\r")
            time.sleep(.2)
            for invoker, mode, name in (("5", "2", "Mehmet"), ("1", "2", "Rike"), ("5", "3", "Mehmet"), ("1", "3", "Rike"), ("0", "3", "Servidor"), ("8", "3", "Robo"),
                                         ("77", "3", "serveradmin"), ("9", "3", "Longe"), ("5", "1", "Mehmet")):
                c.sendall(f"notifytextmessage schandlerid=1 targetmode={mode} msg=[b]merhaba[\\/b]\\s{mode} invokerid={invoker} invokername={name}\n\r".encode())
            for invoker, name, msg in (("5", "Mehmet", "\\sburaya\\sgel"), ("1", "Rike", "eu"), ("5", "Mehmet", "")):
                c.sendall(f"notifyclientpoke schandlerid=1 invokerid={invoker} invokername={name} invokeruid=abc= msg={msg}\n\r".encode())
chats = []
threading.Thread(target=serve, daemon=True).start()
q = TS3Query("K", Speakers(), lambda t: None, lambda n: None, lambda *m: chats.append(m), port=port)
q.start(); time.sleep(1.2); q.stop(); q.join(2)
assert chats == [("Mehmet", "merhaba 2", False), ("Mehmet", "merhaba 3", True), ("Longe", "merhaba 3", True),
                 ("Mehmet", "merhaba 1", False), ("Mehmet", "buraya gel", False, True)], chats  # no geral, só pessoas
assert any("notifytextmessage" in g for g in got) and any("event=notifyclientpoke" in g for g in got)
assert plain("[URL]http://x.com[/URL] [color=red]oi[/color] [1]") == "http://x.com oi [1]"
for ok, expected in ((True, True), (False, False)):
    threading.Thread(target=serve, args=(ok,), daemon=True).start()
    assert test_key("K", port=port) is expected

class Off:
    def translate(self, text, a, b): return f"[{a}>{b}]{text}"
c = Config(); d = __import__("rike.config").config.Dictionary()
class Rec:
    def transcribe(self, pcm, lang): return "merhaba", "tr"
caps = []
p = Pipeline(c, Speakers(), d, Rec(), Translator(Off()), caps.append, print); p.start()
p.push_chat("Mehmet", "selam", True); time.sleep(.3)
c["ui_language"] = "en"; p.push_chat("Mehmet", "selam"); time.sleep(.3); p.stop(); p.join(2)
assert [x.text for x in caps] == ["[tur_Latn>por_Latn]selam", "[tur_Latn>eng_Latn]selam"] and caps[0].chat and [x.general for x in caps] == [True, False], caps

poke = p.process_chat("Mehmet", "buraya gel", False, True); assert poke.notice and poke.chat and not poke.general

# modo leve: sem prévias, e as frases prontas continuam saindo
for light in (False, True):
    seg_ = Segmenter(); seg_.light = light; seg_.set_speed("Rápida")
    loud = np.full(BLOCK, .3, "float32"); quiet = np.zeros(BLOCK, "float32")
    got_ = [x for i in range(40) for x in seg_.feed(loud if i < 30 else quiet, i / 10)]
    assert [x.final for x in got_].count(True) == 1 and any(not x.final for x in got_) is not light, (light, got_)
# nome que grudava em todo mundo
sp = Speakers(); sp.start("Aberto", 0.0)
def turn(name, a, b): sp.start(name, a); sp.stop(name, b)
turn("Ana", 5, 7); assert sp.between(5, 7) == "Ana"  # um nome só: quem começou junto com a frase
turn("Ana", 40, 42); assert sp.between(40, 42.3) == "Ana", sp.between(40, 42.3)
turn("Bob", 50, 52); turn("Ana", 50, 52); assert sp.between(50, 52) in ("Ana", "Bob")
assert sp.between(60, 62) == "Aberto"                          # sozinho, continua com o nome dele
turn("Ana", 71, 71.3); assert sp.between(70, 74) == "Aberto"   # um "ok" no meio de uma fala comprida
assert sp.endless(20) == {"Aberto"} and not sp.endless(10)
sp.clear(); turn("Eco", 1, 3); turn("Ana", 1, 3)
assert sp.between(1, 3, ["Eco"]) == "Ana" and sp.between(1, 3, ["Eco", "Ana"]) == ""

class Sock:
    def __init__(self): self.sent = []
    def sendall(self, b): self.sent.append(b)
def people_query():
    q = TS3Query("K", Speakers(), lambda t: None, lambda n: None); q.sock = Sock(); q._line(q.sock, "selected schandlerid=1")
    q._line(q.sock, "clid=1 cid=2"); q._line(q.sock, "clid=1 client_nickname=Eu client_type=0|clid=5 client_nickname=Ana client_type=0"); return q
def talk(q, on): q._line(q.sock, f"notifytalkstatuschange schandlerid=1 status={on} isreceivedwhisper=0 clid=5")
q = people_query(); talk(q, 1)
q._line(q.sock, "clid=5 client_nickname=Ana2 client_type=0"); talk(q, 0); assert not q.speakers.now()  # trocou de apelido
def aged(answer):
    q = people_query(); talk(q, 1); name, begin = q.talking["1", "5"]; q.talking["1", "5"] = name, begin - 10
    q.asked = {}; assert q._long_talk(time.monotonic()) == {"1"}; q._list(q.sock, "1", " -voice"); assert q.sock.sent[-1] == b"clientlist -voice\n"
    q._line(q.sock, answer); return q.speakers.now()
one = "clid=1 client_nickname=Eu client_type=0"
assert aged(one + "|clid=5 client_nickname=Ana client_type=0 client_flag_talking=0") == set()   # aviso perdido
assert aged(one) == set()                                                                       # saiu
assert aged(one + "|clid=5 client_nickname=Ana client_type=0 client_flag_talking=1") == {"Ana"}  # fala mesmo
assert aged(one + "|clid=5 client_nickname=Ana client_type=0") == {"Ana"}                        # sem a informação, não mexe
q = people_query(); talk(q, 1); q._list(q.sock, "1")
q._line(q.sock, one + "|clid=5 client_nickname=Ana client_type=0 client_flag_talking=0"); assert q.speakers.now() == {"Ana"}  # acabou de começar

# duas abas de servidor: a voz vem da aba 2, mas o TeamSpeak começa respondendo pela 1
class Tabs:
    """ClientQuery falso, com uma lista de pessoas por aba."""
    people = {"1": "clid=9 client_nickname=Eu client_type=0|clid=2 client_nickname=Errado client_type=0",
              "2": "clid=7 client_nickname=Eu client_type=0|clid=2 client_nickname=Bass client_type=0|clid=11 client_nickname=Cor\\sSveta client_type=0"}
    mine = {"1": "9", "2": "7"}
    def __init__(self): self.tab, self.out, self.sent = "1", ["selected schandlerid=1"], []
    def sendall(self, data):
        command = data.decode().strip(); self.sent.append(command)
        ok = "error id=0 msg=ok"
        if command.startswith("use "):
            wanted = command.partition("=")[2]
            if wanted not in self.people: ok = "error id=1799 msg=invalid"
            else: self.tab = wanted
        elif command == "whoami": self.out.append(f"clid={self.mine[self.tab]} cid=1")
        elif command.startswith("clientlist"): self.out.append(self.people[self.tab])
        self.out.append(ok)
    def flush(self, q):
        while self.out: q._line(self, self.out.pop(0))
def speak(q, sock, tab, clid, on): q._line(sock, f"notifytalkstatuschange schandlerid={tab} status={on} isreceivedwhisper=0 clid={clid}")
found = []; q = TS3Query("K", Speakers(), lambda t: None, found.append); sock = Tabs(); q._list(sock, ""); sock.flush(q)
assert q.names["1"]["2"] == "Errado"
q.asked["2"] = -9; t0 = time.monotonic(); speak(q, sock, 2, 2, 1); sock.flush(q); time.sleep(.05)
assert "use schandlerid=2" in sock.sent and q.speakers.between(t0, time.monotonic()) == "Bass"  # o nome chega no meio da fala
speak(q, sock, 2, 2, 0); assert not q.speakers.now()
t0 = time.monotonic(); speak(q, sock, 2, 11, 1); time.sleep(.05); assert q.speakers.between(t0, time.monotonic()) == "Cor Sveta"; speak(q, sock, 2, 11, 0)
speak(q, sock, 2, 7, 1); assert not q.speakers.now()  # você mesmo, na aba 2
speak(q, sock, 1, 2, 1); assert q.speakers.now() == {"Errado"}; speak(q, sock, 1, 2, 0)
speak(q, sock, 5, 3, 1); sock.flush(q); time.sleep(.05); assert "5" not in q.names  # aba que não existe
assert q.speakers.between(time.monotonic() - .04, time.monotonic()) == ""             # sem nome em vez de número
speak(q, sock, 5, 3, 0); Tabs.people["2"] = "clid=2 client_nickname=Outro client_type=0"  # mesmo número, outro servidor
q._line(sock, "notifyconnectstatuschange schandlerid=2 status=connection_established error=0"); sock.flush(q)
assert q.names["2"] == {"2": "Outro"} and set(found) >= {"Bass", "Cor Sveta", "Outro"}, (q.names, found)

# uma pessoa começa antes de a outra parar
from rike.audio import Capture
def dialog(turns, total, names=()):
    """turns: (nome, começo, fim) -> [(nome mostrado, começo, fim)]"""
    sp, segs = Speakers(), []
    cap = Capture(sp, lambda n: False, lambda s: s.final and segs.append(s), print, lambda l: None)
    for i in range(1, int(total * 10) + 1):
        t = i / 10
        for name, a, b in turns:
            if abs(t - a) < .01: sp.start(name, t)
            if abs(t - b) < .01: sp.stop(name, t)
        on = any(a <= t < b for _n, a, b in turns)
        cap.handle(np.full(BLOCK, .3 if on else 0, "float32"), t)
    return [(sp.between(s.begin, s.end), round(s.begin, 1), round(s.end, 1)) for s in segs]
for overlap in (0, .2, .5):
    got_ = dialog([("Ana", .1, 2), ("Bob", 2 - overlap, 4)], 5)
    assert [x[0] for x in got_] == ["Ana", "Bob"], (overlap, got_)
    assert abs(got_[0][2] - 1.9) < .15 and got_[1][1] >= 1.5, (overlap, got_)
assert [x[0] for x in dialog([("Ana", .1, 4), ("Bob", 1.5, 2)], 5)] == ["Ana"]                    # um "ok" no meio
assert [x[0] for x in dialog([("Ana", .1, 2), ("Bob", 1.8, 3.6), ("Cem", 3.4, 5.5)], 6.5)] == ["Ana", "Bob", "Cem"]
assert dialog([("Ana", .1, 3), ("Bob", .1, 3)], 4)[0][0] in ("Ana", "Bob")             # juntos de verdade
assert [x[0] for x in dialog([("Ana", .1, 3), ("Bob", .1, 1.5)], 4)] == ["Ana"]
assert [x[0] for x in dialog([("Ana", .1, 2)], 4)] == ["Ana"]

# a troca de pessoa volta a separar as frases, mesmo com um microfone aberto
from rike.audio import Capture
sp = Speakers(); sp.start("Aberto", -100.0); parts = []
cap = Capture(sp, lambda n: False, parts.append, print, lambda l: None)
loud_ = np.full(BLOCK, .3, "float32")
for i in range(40):
    if i == 0: sp.start("Ana", 0)
    if i == 20: sp.stop("Ana", 2.0); sp.start("Bob", 2.0)
    cap.handle(loud_, i / 10)
assert [x for x in parts if x.final], "não separou"
# microfone aberto com barulho enquanto outra pessoa fala: o nome é o dela, em qualquer ordem
sp = Speakers(); sp.start("Barulho", 0.0); sp.start("Ana", 6.0); sp.stop("Ana", 8.0); assert sp.between(6.1, 8.0) == "Ana" and sp.doubts == 1
sp.start("Bob", 9.0); sp.stop("Barulho", 11.0); sp.stop("Bob", 11.0); assert sp.between(9.1, 11.0) == "Bob" and sp.between(3, 5) == "Barulho"
# "só no histórico" das versões antigas continua valendo
import json
old = pathlib.Path(tempfile.mkdtemp()) / "config.json"
old.write_text(json.dumps({"game_history_only": True, "language": "Russo"}), encoding="utf-8")
assert Config(old)["game_place"] == "historico" and Config(old)["language"] == "Russo"
old.write_text(json.dumps({"game_history_only": True, "game_place": "separado"}), encoding="utf-8"); assert Config(old)["game_place"] == "separado"
# idioma de cada pessoa
from types import SimpleNamespace as NS
c = Config(); c["ui_language"] = "pt"; c["people_languages"] = {"Ana": "Espanhol", "Ivan": "Automático"}; asked = []
class Rec2:
    def transcribe(self, pcm, lang): asked.append(lang); return "oi", lang or "ru"
who = NS(name=""); who.between = lambda b, e, ignored=(): who.name
p = Pipeline(c, who, d, Rec2(), Translator(Off()), None, print)
seg = NS(pcm=None, begin=0, end=0, number=1, final=True); out = []
for who.name in ("Ana", "Mehmet", "Ivan", "Ana + Mehmet", ""):
    out.append(p.process(seg).text)
assert asked == ["es", "tr", None, "es", "tr"], asked
assert [o[1:4] for o in out] == ["spa", "tur", "rus", "spa", "tur"], out
assert p.process_chat("Ivan", "x").text.startswith("[rus") and p.process_chat("Ana", "x").text.startswith("[spa")
c["people_languages"] = {"Ana": "Klingon"}; assert c.language_of("Ana") == "Turco"  # arquivo mexido à mão
c.reset(); assert c["people_languages"] == {}

assert update.numbers("v2.0") == (2, 0, 0) and update.numbers("2.0.1") > update.numbers("2.0")
rel = {"tag_name": "v2.1", "html_url": "https://github.com/riqe05/RikeTranslator/releases/tag/v2.1"}
assert update.newer(rel, "2.0") == ("2.1", rel["html_url"], None) and update.newer(rel, "2.1") is None
assert update.newer(dict(rel, html_url="https://exemplo.com/x"), "2.0") is None

# atualizar com um botão: pasta nova ao lado, conferida, sem mexer na atual
import hashlib, io, zipfile
def package(version, inner=None, extra=None):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as z:
        top = f"RikeTranslator v{version}"
        z.writestr(f"{top}/rike/__init__.py", f'__version__ = "{inner or version}"\n'); z.writestr(f"{top}/RikeTranslator.bat", "x")
        if extra: z.writestr(extra, "x")
    return data.getvalue()
def refused(*args, **kw):
    try: update.install(*args, **kw)
    except (ValueError, OSError): return True
parent = pathlib.Path(tempfile.mkdtemp()); good = package("9.1"); sha = lambda d: hashlib.sha256(d).hexdigest()
page = "https://github.com/riqe05/RikeTranslator/releases/download/v9.1/RikeTranslator-v9.1.zip"
asset = {"name": "RikeTranslator-v9.1.zip", "browser_download_url": page, "digest": "sha256:" + sha(good)}
rel9 = {"tag_name": "v9.1", "html_url": rel["html_url"], "assets": [asset]}
assert update.newer(rel9, "3.5")[2] == (page, sha(good))
assert update.newer(dict(rel9, assets=[dict(asset, digest=None)]), "3.5")[2] is None
assert update.newer(dict(rel9, assets=[dict(asset, browser_download_url="https://exemplo.com/a.zip")]), "3.5")[2] is None
assert refused("9.1", page, "0" * 64, parent, lambda a: good)                                                  # baixou outra coisa
for bad in (package("9.1", "9.0"), package("9.1", extra="RikeTranslator v9.1/../fora.txt"), package("9.1", extra="outro.txt")):
    assert refused("9.1", page, sha(bad), parent, lambda a: bad)
assert not list(parent.iterdir()) and refused("../x", page, sha(good), parent, lambda a: good) and update.replacement("3.5") is None
folder = update.install("9.1", page, sha(good), parent, lambda a: good)
assert folder == parent / "RikeTranslator v9.1" and [x.name for x in parent.iterdir()] == [folder.name] and update.version_in(folder) == "9.1"
assert update.install("9.1", page, sha(good), parent, None) == folder                                          # já estava lá
assert update.replacement("3.5") == folder and update.replacement("9.1") is None
import shutil; shutil.rmtree(folder); assert update.replacement("3.5") is None                                  # apagou a nova: fica na antiga
folder.mkdir(); assert refused("9.1", page, sha(good), parent, lambda a: good)                                 # não mexe em pasta alheia

# correções, destaques e atalhos
from rike.corrections import Corrections
from rike.config import mentions
from rike import hotkeys
from rike.gamechat import Names
path = pathlib.Path(tempfile.mkdtemp()) / "c.json"; k = Corrections(path)
k.set_phrase("Gel, buraya!", "tr", "pt", "Vem cá!"); k.set_nick("281", "sTaougC", "[TUR] Reis"); k = Corrections(path)
assert k.phrase("gel buraya", "tr", "pt") == "Vem cá!" and k.phrase("gel buraya", "tr", "en") is None and k.phrase("gel", "tr", "pt") is None
assert k.nick("281", "sTaoug") == "[TUR] Reis" and k.nick("281", "Kaptan") is None and k.nick("12", "sTaougC") is None
k.set_nick("281", "sTaoug", "Reis 2"); assert k.nicks["281"] == [["sTaoug", "Reis 2"]]
n = Names(k); n.see("281", "[TUR] sTaougC"); assert n.best("281", "[TUR] sTaougC") == "Reis 2" and n.shown["Reis 2"] == ("281", "sTaougC")
k.set_nick("281", "sTaoug", ""); assert k.nick("281", "sTaoug") is None and n.best("281", "[TUR] sTaougC") == "[TUR] sTaougC"
path.write_text("{estragado", encoding="utf-8"); assert Corrections(path).phrases == {} and path.with_suffix(".estragado.json").exists()
c["engine"] = "google"
class Web: blocked_until = 0; translate = lambda self, text, a, b, e, final=True: text
p = Pipeline(c, who, d, Rec2(), Web(), None, print, Corrections(path)); who.name = ""
got_ = p.process(seg); assert (got_.source, got_.language, got_.engine) == ("oi", "tr", "google")
Web.blocked_until = time.monotonic() + 99; assert p.process_chat("a", "x").engine == "offline"; c["engine"] = "offline"
assert mentions("Rike, ilha", "vamos para a ILHA!") and mentions("munição", "sem municao") and mentions("rike", "", "Rike'ye git") and not mentions("ilha", "maravilhas") and not mentions(" , ", "a")
assert hotkeys.parse("Ctrl+Alt+S") == (3, 0x53) and hotkeys.parse("F9") == (0, 0x78) and hotkeys.parse("Shift+Num3") is None
for bad in ("S", "F", "Shift+S", "Ctrl+", "", "Ctrl+Ç", "Num1"): assert hotkeys.parse(bad) is None, bad
assert all(hotkeys.parse(combo) for combo in hotkeys.DEFAULT_KEYS.values())
from rike.pages import KEYS; assert set(KEYS) == set(hotkeys.DEFAULT_KEYS) and all(x in i18n.EN for x in KEYS.values())

# Google só nos chats, e nova tentativa antes de deixar para o PC
from rike import engine as engine_
class Seen:
    blocked_until = 0; used = []
    def translate(self, text, a, b, e, final=True): self.used.append(e); return text
c.reset(); c["chat_google"] = True; p = Pipeline(c, who, d, Rec2(), Seen(), None, print, Corrections(path)); who.name = ""
p.process(seg); p.process_chat("a", "x"); p.process_game("a", "we need more ships here"); assert Seen.used == ["offline", "google", "google"], Seen.used; c["chat_google"] = False
tries = []
def web(fail):
    def call(text, a, b):
        tries.append(1)
        if len(tries) <= fail: raise OSError
        return "ok"
    return call
t = Translator(Off(), web(1)); assert t.translate("x", "tr", "pt", "google") == "ok" and len(tries) == 2 and t.blocked_until == 0
tries.clear(); t = Translator(Off(), web(99)); now_ = time.monotonic(); assert t.translate("x", "tr", "pt", "google").startswith("[tur") and 15 < t.blocked_until - now_ < 25
for _ in range(5): t.blocked_until = 0; t.translate("x", "tr", "pt", "google")
assert 290 < t.blocked_until - time.monotonic() <= 300
# avisos de voz do próprio TeamSpeak
from rike.announcer import is_notice
for x in ("Microfone activado", "Microphone muted. Microphone activated.", "User joined your channel", "O usuário juntou-se ao seu canal.", "You were moved to another channel"): assert is_notice(x, "Ana"), x
for x in ("my microphone was muted during the fight", "come to my channel", "o som do jogo está alto", "", "vamos para o canal"): assert not is_notice(x), x
assert is_notice("Connected") and not is_notice("Connected", "Ana")
class Voice: transcribe = lambda self, pcm, lang: ("User joined your channel", "en")
assert Pipeline(c, who, d, Voice(), Seen(), None, print, Corrections(path)).process(seg) is None

c["api_key"] = "AAAA-BBBB-CCCC-DDDD-EEEE-FFFF"
logs.PATH.write_text(f"auth apikey={c['api_key']}\nerro em {pathlib.Path.home()}/x url ?client=gtx&q=segredo&a=1\n", encoding="utf-8")
report = logs.report(c)
assert c["api_key"] not in report and "segredo" not in report and str(pathlib.Path.home()) not in report, report

# todo texto passado a tr() tem versão em inglês
missing = []
for path in (ROOT / "rike").glob("*.py"):
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Call):
            called = getattr(node.func, "id", "") or getattr(node.func, "attr", "")
            args = node.args[:1] if called == "tr" else node.args if path.name == "pages.py" and called in (
                "Form", "section", "note", "toggle", "row", "slider", "button") else []
            for a in args:
                if isinstance(a, ast.Constant) and isinstance(a.value, str) and not a.value.replace("_", "").islower() | (not a.value):
                    if a.value not in i18n.EN: missing.append((path.name, a.value))
                elif isinstance(a, ast.Constant) and isinstance(a.value, str) and " " in a.value and a.value not in i18n.EN:
                    missing.append((path.name, a.value))
from rike.pages import GROUPS, MOVERS, PLACES
from rike.status import PARTS
missing += [x for x in [*GROUPS, *MOVERS.values(), *PARTS.values()] if x not in i18n.EN]
missing += [x for pair in PLACES.values() for x in pair if x not in i18n.EN]
from rike.app import HINTS
for hint in HINTS.values():
    for text in ([hint] if isinstance(hint, str) else [hint("Automático"), hint("Turco")]):
        if text not in i18n.EN: missing.append(text)
from rike.app import ENGINES, TABS
for text in [*Segmenter.SPEEDS, *ENGINES.values(), *TABS]:
    if text not in i18n.EN: missing.append(text)
assert not missing, missing
print("LOGICA OK")
