"""Compara jeitos de traduzir frases de chat (só quando pedido)."""
import os, pathlib, re, sys, tempfile
for stream in (sys.stdout, sys.stderr): stream.reconfigure(encoding="utf-8", errors="replace")
os.environ["RIKE_DIR"] = tempfile.mkdtemp(); sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from rike.engine import Offline, google
S = ["bir daha girmezsin olur biter kardeşim :D", "Admin sandıktan neden zarar ediyoruz ki amacı ne sandığın tam olarak zararlıysa",
 "yani ben bakıyorum yeteneği itemi çıkartmak için tine açarım mesela çünkü savaşta arkadaşımı kurtarırım bu bile bişey inciyi napacaksınız mesela",
 "Sandık kar amaçlı olmalı hep böyledir bu", "3 adası olan için zarar değil :D adanız olmadığı için alışık değilsiniz galiba", "haklısın o konuda diyorum ya",
 "bana cıktı admin", "ayrıca sandıklarda yeni itemler var arkadaşlar", "bunu herkese anlatamazsin",
 "Sonunda sanırım beni anlayan ekip geldi bu böyle olmazsa denge sağlanmaz arkadaşlar bilginize burayı 3 günlük aç kapa oyunlarla karıştırmayınız.",
 "sende seni anlayan gercekten oyunu istatistikleri bilen analiz yapan oyunculari dinle lutfen", "admin en azından krakene girişi düzeltmelisiniz diğerlerine bişey demem",
 "Sayın admin sizin de kusurunuz şu iyi bilgilendirme yapılmamış özellikle wikide! yeni itemler anlatılmamış", "Salla çokda önemli değil basmıyorda kafası napacaksın",
 "hic bir oyunda kraken mekaniği matematiği oyle olmaz", "reis tickete bakarmısın adam gemi üstünden küfür ediyor", "kollari kesersin but cikar. cok iyi oduller verir"]
N = {"bişey": "bir şey", "napacaksınız": "ne yapacaksınız", "napacaksın": "ne yapacaksın", "cıktı": "çıktı", "anlatamazsin": "anlatamazsın", "gercekten": "gerçekten", "oyunculari": "oyuncuları",
 "lutfen": "lütfen", "çokda": "çok da", "hic": "hiç", "oyle": "öyle", "kollari": "kolları", "cikar": "çıkar", "cok": "çok", "oduller": "ödüller", "basmıyorda": "basmıyor da", "bakarmısın": "bakar mısın", "sende": "sen de", "admin": "yönetici", "itemi": "eşyayı", "itemler": "eşyalar"}
off = Offline(False)
def run(text, beam):
    tokens = ["tur_Latn", *off.tokenizer.encode(text, add_special_tokens=False).tokens, "</s>"]
    r = off.model.translate_batch([tokens], target_prefix=[["por_Latn"]], beam_size=beam, max_decoding_length=200, no_repeat_ngram_size=3)
    return off.tokenizer.decode([off.tokenizer.token_to_id(t) for t in r[0].hypotheses[0][1:]], skip_special_tokens=True).strip()
def norm(t): return re.sub(r"\s*:D", "", " ".join(N.get(w.lower(), w) for w in t.split()))
def split(t, beam): return " ".join(run(p[0].upper() + p[1:] + ("" if p[-1] in ".!?" else "."), beam) for p in re.split(r"(?<=[.!?])\s+", t) if p)
for s in S:
    print("ORIG ", s); print("  HOJE ", run(s, 2)); print("  B5   ", run(s, 5)); print("  NORM ", split(norm(s), 5))
    try: print("  GOOG ", google(s, "tr", "pt")); print("  GOOGN", google(norm(s), "tr", "pt"))
    except Exception as e: print("  GOOG ", type(e).__name__, str(e)[:80])
