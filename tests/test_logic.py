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
            c.sendall(b"clid=1 client_nickname=Rike client_type=0|clid=5 client_nickname=Mehmet client_type=0\n\r")
            time.sleep(.2)
            for invoker, mode, name in (("5", "2", "Mehmet"), ("1", "2", "Rike"), ("5", "3", "Mehmet"), ("5", "1", "Mehmet")):
                c.sendall(f"notifytextmessage schandlerid=1 targetmode={mode} msg=[b]merhaba[\\/b]\\s{mode} invokerid={invoker} invokername={name}\n\r".encode())
chats = []
threading.Thread(target=serve, daemon=True).start()
q = TS3Query("K", Speakers(), lambda t: None, lambda n: None, lambda n, t: chats.append((n, t)), port=port)
q.start(); time.sleep(1.2); q.stop(); q.join(2)
assert chats == [("Mehmet", "merhaba 2"), ("Mehmet", "merhaba 1")], chats
assert any("notifytextmessage" in g for g in got)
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
p.push_chat("Mehmet", "selam"); time.sleep(.3)
c["ui_language"] = "en"; p.push_chat("Mehmet", "selam"); time.sleep(.3); p.stop(); p.join(2)
assert [x.text for x in caps] == ["[tur_Latn>por_Latn]selam", "[tur_Latn>eng_Latn]selam"] and caps[0].chat, caps

# modo leve: sem prévias, e as frases prontas continuam saindo
for light in (False, True):
    seg_ = Segmenter(); seg_.light = light; seg_.set_speed("Rápida")
    loud = np.full(BLOCK, .3, "float32"); quiet = np.zeros(BLOCK, "float32")
    got_ = [x for i in range(40) for x in seg_.feed(loud if i < 30 else quiet, i / 10)]
    assert [x.final for x in got_].count(True) == 1 and any(not x.final for x in got_) is not light, (light, got_)
# idioma de cada pessoa
from types import SimpleNamespace as NS
c = Config(); c["ui_language"] = "pt"; c["people_languages"] = {"Ana": "Espanhol", "Ivan": "Automático"}; asked = []
class Rec2:
    def transcribe(self, pcm, lang): asked.append(lang); return "oi", lang or "ru"
who = NS(name=""); who.between = lambda b, e: who.name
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
assert update.newer(rel, "2.0")[0] == "2.1" and update.newer(rel, "2.1") is None
assert update.newer(dict(rel, html_url="https://exemplo.com/x"), "2.0") is None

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
from rike.app import HINTS
for hint in HINTS.values():
    for text in ([hint] if isinstance(hint, str) else [hint("Automático"), hint("Turco")]):
        if text not in i18n.EN: missing.append(text)
from rike.app import ENGINES, TABS
for text in [*Segmenter.SPEEDS, *ENGINES.values(), *TABS]:
    if text not in i18n.EN: missing.append(text)
assert not missing, missing
print("LOGICA OK")
