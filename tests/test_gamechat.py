"""Lê um chat desenhado como o do jogo e confere mensagens, idiomas e o dicionário pirata."""
import os, sys, tempfile, pathlib
os.environ.setdefault("RIKE_DIR", tempfile.mkdtemp())
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
for stream in (sys.stdout, sys.stderr):
    stream.reconfigure(encoding="utf-8", errors="replace")
from PIL import Image, ImageDraw, ImageFont
from rike import gamechat, nickname, pirata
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
assert clean("★CØRSAN★") == "CORSAN" and clean("βŁ.βĚLi,77") == "BL BELi 77" and clean("ÇAĞRI_ŞİMŞEK") == "ÇAĞRI_ŞİMŞEK", clean("βŁ.βĚLi,77")
for n in range(6): names.see("7", clean("[TUR] Kaptan")); names.see("8", clean("[TUR] Reis"))
raw = ["[TUR] βŁ.βËLi,77", "[T0R] βŁ.βĚLi,77", "[UR] βŁ.βLI,77", "[TUR] βŁ.βĚLi,77", "[] β 77"]
for r in raw: names.see("64", clean(r))
shown = {names.best("64", clean(r)) for r in raw}; print("apelido:", shown); assert shown == {"[TUR] BL BELi 77"}
names.see("64", "Capitana"); assert names.best("64", "Capitana") == "Capitana" and names.best("64", clean(raw[0])) == "[TUR] BL BELi 77"  # número repetido
names.see("9", clean("[UR] Ana")); assert names.best("9", "Ana") == "[TUR] Ana"
for r in ("[TUR] βŁ.βL,77", "[UR] βŁ.βL,77") * 15: names.see("64", clean(r)); assert names.best("64", clean(r)) == "[TUR] BL BELi 77"  # não encolhe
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
# aviso da equipe sem nome, mensagem privada, aviso automático, links e janelas por cima do chat
def staff_line(image, y, tag, message, color):
    draw = ImageDraw.Draw(image); draw.text((8, y), tag, font=font(), fill=color)
    draw.text((8 + draw.textlength(tag, font=font()), y), message, font=font(), fill="#d8d8d8"); return image
photo = staff_line(chat(["64 | [BOZ] Ana: we have more ships", "", "148 | [BOZ] Bob: good morning friends"]), 31, "ADM", " | Due to the upcoming update", "#d02828")
notice = gamechat.parse(reader.lines(photo)); print("aviso:", notice)
assert [m[1] for m in notice] == ["[BOZ] Ana", "ADM", "[BOZ] Bob"] and notice[1][2].startswith("Due to") and notice[0][2].endswith("ships"), notice
photo = staff_line(chat(["148 | [BOZ] Bob: good morning friends", ""]), 31, "Whisper | 64 | [BOZ] Ana", ": come to the island", "#5070e0")
private = gamechat.parse(reader.lines(photo)); print("privada:", private); assert private[1][0] == "64" and private[1][1].endswith("Ana") and "island" in private[1][2], private
assert gamechat.parse(["DM | Almirante: hello"])[0][1] == "ADM Almirante" and gamechat.parse(["WHISPER | Ana: hello"])[0][1] == "Ana"
assert gamechat.parse(["64 | [A] Ana: hello all", "Bob Banned for 30m by System"]) == [("64", "[A] Ana", "hello all")]
assert gamechat.parse(["64 | [A] Ana: look https://x.com/a?b=1 now"])[0][2] == "look now"
assert clean("[SAS] XORMANX[C ]M") == "[SAS] XORMANX" and gamechat.Names.split("[NOX] N X] RAPTO run") == ("NOX", "RAPTO run") and gamechat.Names.split("[A] MAX") == ("A", "MAX")
n = gamechat.Names(); [n.see("277", r) for r in ("YILDIZX", "XYILDIZ", "YILDIZ", "YILDIIZ X")]; assert n.best("277", "YILDIZX") == "YILDIZ", n.best("277", "YILDIZX")
n = gamechat.Names(); n.see("277", "YILDIZX"); assert n.best("277", "YILDIZX") == "YILDIZX"; n.see("277", "YILDIZ"); assert n.best("277", "YILDIZX") == "YILDIZ"
n = gamechat.Names(); n.see("5", "MAX"); n.see("5", "MAX"); assert n.best("5", "MAX") == "MAX"
n = gamechat.Names(); [n.see("64", r) for r in ("54", "[BOZ] LIMAN 54", "[BOZ] LIMAN 54", "54")]; assert n.best("64", "54") == "[BOZ] LIMAN 54", n.best("64", "54")
kept = pathlib.Path(tempfile.mkdtemp()) / "nicks.json"; n = gamechat.Names(path=kept); [n.see("64", "[BOZ] LIMAN") for _ in range(9)]; n.save()
n = gamechat.Names(path=kept); n.see("64", "[BZ] LMAN"); assert n.best("64", "[BZ] LMAN") == "[BOZ] LIMAN"  # no outro dia já sai certo
kept.write_text("{x", encoding="utf-8"); assert gamechat.Names(path=kept).people == {}
white = Image.new("RGB", (160, 160), "white"); cover = [[1] * 16 for _ in range(16)]; assert gamechat.hide_others(white.copy(), cover).getcolors() == [(25600, (255, 255, 255))]
cover[15][0] = 2; hidden = gamechat.hide_others(white.copy(), cover); assert hidden.getpixel((3, 156)) == (0, 0, 0) and hidden.getpixel((80, 80)) == (255, 255, 255)
got.clear(); fake = Lines(["MOD | site: we have a new page here"], ["64 | [TUR] Ana: we need many ships"]); shade = iter(range(9)); game.memory.seen.clear(); game.last = None
for _ in range(2): game.step(fake)
assert got == [("[TUR] Ana", "we need many ships")], got  # sem número na tela não é o chat
assert pipe.process_game("x", "kuzen").text == "Primo." and pipe.process_game("x", "evet").text == "Sim."
if sys.platform == "win32": print("janelas:", len({w for row in gamechat.owners([0, 0, 600, 400]) for w in row})); assert gamechat.grab([0, 0, 200, 100]).size == (200, 100)
# o nick é recortado da tela, sem os dois-pontos nem a mensagem
photo = chat(["64 | [BOZ] ★Ana★: we have more ships", "148 | Bob: good morning my friends"]); lines_ = reader.lines(photo); print("recortes:", {k: v.size for k, v in reader.pictures.items()})
ana = next(v for k, v in reader.pictures.items() if k[0] == "64" or "na" in k[1]); draw = ImageDraw.Draw(photo)
assert abs(ana.width - draw.textlength("[BOZ] ★Ana★", font=font())) <= 5 and ana.mode == "RGBA", ana.size
assert 0 < ana.info["nick"] < ana.width / 2 and nickname.fit(ana, 22, 60, False).width <= 60
# emojis no nick: sem a barra e sem os dois-pontos na leitura, a mensagem não pode grudar na do jogador de cima
def emoji_line(image, y, number, nick, message, skull=True):
    draw, x = ImageDraw.Draw(image), 8
    draw.text((x, y), f"{number} ", font=font(), fill="#707070"); x += draw.textlength(f"{number} ", font=font())
    draw.line((x + 1, y - 1, x + 1, y + 19), fill="#585858"); x += 9
    for side in (0, 1):
        if side: draw.text((x, y), nick, font=font(), fill="#c8a018"); x += draw.textlength(nick, font=font()) + 3
        for color in ("#f0f0f0", "#f0a020")[::-1 if side else 1]:
            draw.ellipse((x, y + 1, x + 15, y + 16), fill=color); draw.rectangle((x + 4, y + 6, x + 6, y + 9), fill="#101010"); x += 18
    draw.text((x + 1, y), ": " + message, font=font(), fill="#d8d8d8")
photo = chat(["452 | Marina: el barco esta listo", "", "452 | Marina: vamos a la isla", ""])
emoji_line(photo, 31, "389", "ProFeno", "todos los piratas vienen"); emoji_line(photo, 77, "389", "ProFeno", "XD"); emoji = gamechat.parse(reader.lines(photo)); print("emojis:", emoji)
assert [m[0] for m in emoji] == ["452", "389", "452", "389"] and all("Fen" in emoji[n][1] for n in (1, 3)) and "piratas" in emoji[1][2] and emoji[3][2].upper() == "XD", emoji
assert reader.pictures[emoji[1][:2]].width > ImageDraw.Draw(photo).textlength("ProFeno", font=font()) + 60  # os emojis das duas pontas
assert gamechat.parse(["452 | [A] Ana: hello all", "389Bobsee you"], {"389"}) == [("452", "[A] Ana", "hello all")] and gamechat.parse(["452 | [A] Ana: we need", "50 ships"], {"389"})[0][2] == "we need 50 ships"
n = gamechat.Names(); assert n.best("77", "·") == "Jogador 77"
# o mar do jogo atrás do chat, claro ou escuro
import numpy as np
def over_sea(image, color):
    text = np.asarray(image).astype(float); cover = np.clip((text.max(axis=2) - 25) / 90, 0, 1)[..., None]
    waves = np.sin(np.arange(image.height)[:, None] / 5 + np.arange(image.width)[None] / 23)[..., None] * 14
    return Image.fromarray(np.clip(text * cover + (np.array(color) + waves) * (1 - cover), 0, 255).astype("uint8"))
for sea in ((15, 45, 60), (25, 85, 120), (40, 130, 170)):
    wet = gamechat.parse(reader.lines(over_sea(photo, sea))); print("mar:", wet)
    assert [m[0] for m in wet] == ["452", "389", "452", "389"] and all("Fen" in wet[n][1] for n in (1, 3)) and "piratas" in wet[1][2], wet
dark = np.asarray(photo); assert nickname.on_black(dark) is dark
n = gamechat.Names(); n.see("389", "PoLvoFino"); assert n.number_of("fLvoFino") == "389" and n.number_of("Marina") == ""
# some da vista: avisa uma vez, e de novo quando volta
views, clock = [], [100.0]; spy = gamechat.GameChat(lambda: 0, lambda n, t: None, print, numbered=True, on_seen=views.append); real_time, gamechat.time = gamechat.time, type("T", (), {"monotonic": staticmethod(lambda: clock[0])})
spy.seen_at = 100.0; spy._notice(False); clock[0] = 109; spy._notice(False); spy._notice(False); spy._notice(True); assert views == [False, True]
# mensagem comprida na última linha: espera aparecer inteira
got.clear(); clock[0] = 200.0; wait_ = gamechat.GameChat(lambda: 0, lambda n, t: got.append(t), print, numbered=True, capture=lambda r: Image.new("RGB", (9, 9), (next(tints) * 20, 0, 0))); tints = iter(range(200)); wait_.memory.first = False
class Half(Lines): open_end = True
short, full = "7 | [A] Ana: we need many more ships", "7 | [A] Ana: we need many more ships in the north island"
wait_.step(Half(["9 | [A] Bob: hello my friends", short])); assert got == ["hello my friends"], got
clock[0] += 1.2; wait_.step(Lines(["9 | [A] Bob: hello my friends", full])); assert got[1:] == ["we need many more ships in the north island"], got
clock[0] += 1.2; wait_.step(Half([full, "8 | [A] Cem: this one never shows the rest"])); assert len(got) == 2
clock[0] += 3.1; wait_.step(Half([full, "8 | [A] Cem: this one never shows the rest"])); assert got[2:] == ["this one never shows the rest"], got  # não veio: mostra assim mesmo
clock[0] += 1.2; wait_.step(Half(["8 | [A] Cem: this one never shows the rest", "5 | [A] Eva: going away from the screen"])); assert len(got) == 3
clock[0] += 1.2; wait_.step(Lines(["4 | [A] Ivo: another message is here now"])); assert got[3:] == ["going away from the screen", "another message is here now"], got
gamechat.time = real_time
# o 64 não pode virar o 6, nem o 43 virar o 4, porque já existem; "3891" é o 389 só com o mesmo nick
got.clear(); mix = gamechat.GameChat(lambda: 0, lambda n, t: got.append((n, t)), print, numbered=True, capture=lambda r: Image.new("RGB", (9, 9), (next(tints) * 20, 0, 0))); mix.memory.first = False
for number, nick in (("6", "[TUR] Kurt"), ("4", "Duman"), ("38", "Lobo"), ("389", "PoLvoFino")):
    for _ in range(3): mix.names.see(number, nick)
tints = iter(range(200)); mix.step(Lines(["64 | [BOZ] Liman: tamamdir kuzenim allah kabul etsin", "43 | [TUR] Hasan: nasil kastin o kadar puani", "3891 | PoLvoFno: vamos todos a la isla", "381 | [TUR] Selim: gemi lazim arkadaslar"]))
assert [n for n, _t in got] == ["[BOZ] Liman", "[TUR] Hasan", "PoLvoFino", "[TUR] Selim"], got
# conferência da área marcada
big_ = chat([f"{n} | [BOZ] Marina: we have {n} more ships here" for n in range(400, 412)]); r_ = gamechat.Reader()
good_ = gamechat.check(big_, r_); print("área boa:", good_); assert len(good_["messages"]) == 12 and not good_["left"] and not good_["right"] and 10 <= good_["rows"] <= 15, good_
cut_ = gamechat.check(big_.crop((21, 0, 200, 100)), r_); print("área ruim:", cut_); assert cut_["left"] and cut_["right"] and cut_["rows"] < 9, cut_
assert gamechat.check(Image.new("RGB", (300, 200), "#103050"), r_)["messages"] == []
# área pequena, com a primeira linha cortada ao meio: a letra não pode mudar de tamanho nem sair texto errado
tall = chat([f"64 | [BOZ] Marina: we have {n} more ships here" for n in range(8)]); small = gamechat.Reader(); sizes = []
for y in range(0, 60, 7):
    small.lines(tall.crop((0, y, 440, y + 105))); sizes += [nickname.fit(p, 24).width for p in small.pictures.values()]
print("tamanhos:", sizes); assert len(sizes) > 5 and max(sizes) - min(sizes) <= 0.15 * max(sizes), sizes
class Pictures(Lines):
    pictures = {("64", "[TUR] Ana"): ana}
shade = iter(range(9)); got.clear(); game.memory.seen.clear(); game.last = None; game.step(Pictures(["64 | [TUR] Ana: come here with ships"]))
assert got == [("[TUR] Ana", "come here with ships")] and game.pictures["[TUR] Ana"] is ana
assert pipe.process_game("x", "come here", ("64", "Ana"), ana).picture is ana
# anúncio da aliança: verde, sem número, separado do jogador de cima e com o nome de quem anunciou
ad = ["[Anúncio da aliança] marina. [BOZ]: herkes 6-1 ada herkess", "88 | Lobo[tD]: foi pra onde capitão?", "[Anúncio da aliança] marina. [BOZ]: ARKDASLAR ADA İPTALL", "GITMEYIN 6-1 ee"]
assert gamechat.parse(ad) == [("", "[Anúncio] marina", "herkes 6-1 ada herkess"), ("88", "Lobo[tD]", "foi pra onde capitão?"), ("", "[Anúncio] marina", "ARKDASLAR ADA İPTALL GITMEYIN 6-1 ee")], gamechat.parse(ad)
assert gamechat.has_numbers(ad[:1]) and gamechat.has_headers(ad[:1])
assert gamechat.parse(["[Alliance announcement] Ana [WAR]: all to 6-1"]) == [("", "[Anúncio] Ana", "all to 6-1")]
assert gamechat.parse(["88 | [ALIANCA] Ana: hello friends"])[0][0] == "88" and not gamechat.NOTICE.match("[ALIANCA] Ana: hello")
from rike import pirata as pirata_
assert pirata_.expand("ARKDASLAR ADA İPTALL GITMEYIN 6-1", "tr") == "arkadaşlar ada iptal gitmeyin 6-1", pirata_.expand("ARKDASLAR ADA İPTALL GITMEYIN 6-1", "tr")
assert pirata_.expand("YARDIM LAZIM", "tr") == "yardım lazım" and pirata_.expand("ALL TO 6-1", "en") == "ALL TO 6-1"
got.clear(); alerts = gamechat.GameChat(lambda: 0, lambda n, t: got.append((n, t)), print, numbered=True, capture=lambda r: Image.new("RGB", (9, 9), (next(tints) * 20, 0, 0))); alerts.memory.first = False
tints = iter(range(9)); alerts.step(Lines(ad)); alerts.step(Lines(ad)); assert [n for n, _t in got] == ["[Anúncio] marina", got[1][0], "[Anúncio] marina"] and got[1][0].startswith("Lobo") and len(got) == 3, got
told = pipe.process_game("[Anúncio] marina", "everyone come to the island"); assert told.notice and told.name == "marina", told
assert not errors
print("CHAT DO JOGO OK")
