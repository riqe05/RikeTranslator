"""Lê um chat desenhado como o do jogo e confere mensagens, idiomas e o dicionário pirata."""
import os, sys, tempfile, pathlib
os.environ.setdefault("RIKE_DIR", tempfile.mkdtemp())
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
for stream in (sys.stdout, sys.stderr):
    stream.reconfigure(encoding="utf-8", errors="replace")
from PIL import Image, ImageDraw, ImageFont
from rike import gamechat, pirata
from rike.config import Config, Dictionary
from rike.pipeline import Pipeline

LINES = ["el barco esta listo",
         "389 | [SAS] ☠BarbaRoja☠: necesito mucha ayuda en la",
         "isla porque vienen los piratas",
         "452 | [SAS] Corsario: jajaja",
         "452 | [SAS] Veli: adaya gelin yardım lazım",
         "389 | [TR] Mehmet: şu gemiyi batırın çabuk",
         "389 | [EN] Bob: we need help at the island"]

def font():
    for path in ("C:/Windows/Fonts/segoeui.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(path):
            return ImageFont.truetype(path, 15)
    return ImageFont.load_default(15)

def chat(lines):
    image = Image.new("RGB", (440, 14 + 23 * len(lines)), "#14100c")
    draw = ImageDraw.Draw(image)
    for i, line in enumerate(lines):
        x, y = 8, 8 + i * 23
        head, bar, rest = line.partition(" | ")
        parts = [(line, "#d8d8d8")]
        if bar:  # número cinza, apelido amarelo e mensagem branca, como no jogo
            name, _colon, text = rest.rpartition(": ")
            parts = [(head + " | ", "#8a8a8a"), (name, "#d0a020"), (": " + text, "#d8d8d8")]
        if bar and not head.isdigit():  # moderador: tudo colorido até o ":"
            color = "#d03028" if head == "ADMIN" else "#2f6fd6"
            parts = [(head + " | " + name, color), (": " + text, "#d8d8d8")]
        for part, color in parts:
            draw.text((x, y), part, font=font(), fill=color)
            x += draw.textlength(part, font=font())
    return image

reader = gamechat.Reader()
got, errors = [], []
frames = [chat(LINES), chat(LINES), chat(LINES[2:] + ["452 | [SAS] Veli: düşman filosu geliyor"])]
game = gamechat.GameChat(lambda: [0, 0, 1, 1], lambda n, t: got.append((n, t)), errors.append,
                         capture=lambda region: frames.pop(0))
game.step(reader)
print("primeira leitura:", got)
assert len(got) == 2 and "gemiyi" in got[0][1] and "island" in got[1][1], got
game.memory.first = True; game.memory.seen.clear(); got.clear(); game.last = None
everything = gamechat.parse(reader.lines(chat(LINES)))
print("mensagens:", everything)
assert [m[0] for m in everything] == ["389", "452", "452", "389", "389"], everything
assert everything[0][2].endswith("los piratas"), everything[0]
assert [gamechat.detect(m[2]) for m in (everything[0], everything[2], everything[3], everything[4])] == ["es", "tr", "tr", "en"]
memory = gamechat.Memory(); memory.new(everything)
later = gamechat.parse(reader.lines(chat(LINES[2:] + ["452 | [SAS] Veli: düşman filosu geliyor"])))
fresh = memory.new(later)
print("novas:", fresh)
assert len(fresh) == 1 and "filosu" in fresh[0][1], fresh
tricky = gamechat.parse(reader.lines(chat(["452 | [SAS] N:ck <attack> x: vamos a la isla"])))
print("apelido com dois pontos:", tricky)
assert tricky[0][2] == "vamos a la isla", tricky
staff = gamechat.parse(reader.lines(chat(["806 | [TR] Veli: adaya gelin yardım lazım",
                                          "MOD | Capitan: this is the last warning",
                                          "please respect the rules",
                                          "ADMIN | Almirante: vamos a cerrar el chat",
                                          "452 | [SAS] Bob: we need help"])))
print("moderadores:", staff)
assert [(m[0], m[1]) for m in staff] == [("806", "[TR] Veli"), ("", "MOD Capitan"), ("", "ADMIN Almirante"),
                                         ("452", "[SAS] Bob")], staff
assert staff[0][2].endswith("lazım") and staff[1][2] == "this is the last warning please respect the rules", staff
assert staff[2][2] == "vamos a cerrar el chat", staff
assert not gamechat.worth_translating("jajajjaja") and not gamechat.worth_translating(":v")

# apelido enfeitado: cada leitura sai de um jeito
names = gamechat.Names()
clean = gamechat.clean_name
assert clean("★KØRPIØ★") == "KORPIO" and clean("βĐ.βĚLi,54") == "BD BELi 54" and clean("ÇAĞRI_ŞİMŞEK") == "ÇAĞRI_ŞİMŞEK", clean("βĐ.βĚLi,54")
for n in range(6): names.see("7", clean("[TUR] Kaptan")); names.see("8", clean("[TUR] Reis"))
raw = ["[TUR] βĐ.βËLi,54", "[T0R] βĐ.βĚLi,54", "[UR] βĐ.βLI,54", "[TUR] βĐ.βĚLi,54", "[] β 54"]
for r in raw: names.see("64", clean(r))
shown = {names.best("64", clean(r)) for r in raw}; print("apelido:", shown); assert shown == {"[TUR] BD BELi 54"}
names.see("64", "Capitana"); assert names.best("64", "Capitana") == "Capitana" and names.best("64", clean(raw[0])) == "[TUR] BD BELi 54"  # número repetido
names.see("9", clean("[UR] Ana")); assert names.best("9", "Ana") == "[TUR] Ana"
for r in ("[TUR] βĐ.βL,54", "[UR] βĐ.βL,54") * 15: names.see("64", clean(r)); assert names.best("64", clean(r)) == "[TUR] BD BELi 54"  # não encolhe
def label(number, text): n = gamechat.Names(); n.see(number, clean(text)); return n.best(number, clean(text))
assert label("1", "乂VABIO乂") == label("1", "XVABIOX") == "VABIO" and label("1", "XGIRAX80[C★]™") == "GIRA80" and label("1", "Xena") == "Xena"
assert label("1", "[2λ2] sTrσиg™") == "[ƧΛƧ] sTrong" and label("1", "[TUR]テ Lagos.67") == "[TUR] Lagos 67" and label("1", "孔亏讯") == "孔亏讯"
assert label("328", "-Δ") == "Jogador 328"
green = gamechat.parse(["12 | [TUR] Ana: hello friends", "SMOD | Almirante: Gerekli ceza verilmiştir"]); assert green[1][1:] == ("SMOD Almirante", "Gerekli ceza verilmiştir")
assert names.best("", "MOD Capitan") == "MOD Capitan"
# a mesma mensagem não aparece de novo quando a leitura muda um pouco ou o fim fica escondido
memory = gamechat.Memory(); memory.first = False
assert memory.new([("64", "x", "vamos todos a la isla del norte ahora mismo")])
assert not memory.new([("64", "x", "vamos todos a la isla del norte")]) and not memory.new([("", "x", "vamos todos a la isla del nortc ahora mismo")])
assert memory.new([("64", "x", "vamos todos a la isla del sur, no al norte")]) and memory.new([("12", "x", "ayuda")]) and memory.new([("13", "x", "ayuda")])
# outra janela na frente do jogo
class Lines:
    def __init__(self, *frames): self.frames = list(frames)
    def lines(self, image): return self.frames.pop(0)
got, seen_numbers, shade = [], [], iter(range(9))
game = gamechat.GameChat(lambda: 0, lambda n, t: got.append((n, t)), errors.append, on_numbered=lambda: seen_numbers.append(1),
                         capture=lambda region: Image.new("RGB", (4, 4), (next(shade) * 25, 0, 0)))
fake = Lines(["64 | [TUR] Ana: we need more ships"], ["Videos for you", "Some long page title"], ["64 | [TUR] Ana: they are coming now"])
for _ in range(3): game.step(fake)
assert got == [("[TUR] Ana", "we need more ships"), ("[TUR] Ana", "they are coming now")] and seen_numbers == [1], got

class Fake:
    def translate(self, text, a, b, engine="offline", final=True): return f"{a}>{b}:{text}"
pipe = Pipeline(Config(), None, Dictionary(), None, Fake(), None, None)
assert pipe.process_game("x", "yardım").text == "Ajuda!"
assert pipe.process_game("x", "gg").text == "Boa partida!"
assert pipe.process_game("x", "xq no vamos a la isla").text == "es>pt:porque no vamos a la isla"
assert pipe.process_game("x", "eu não sei onde está o navio") is None  # já está em português
assert pirata.expand("slm kanka", "tr") == "selam kanka"
assert not errors
print("CHAT DO JOGO OK")
