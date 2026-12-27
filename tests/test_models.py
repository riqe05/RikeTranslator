"""Baixa os modelos do modo normal e do leve e compara memória, tempo e tradução (só quando pedido: são GBs)."""
import os, pathlib, subprocess, sys, tempfile, time
for stream in (sys.stdout, sys.stderr):
    stream.reconfigure(encoding="utf-8", errors="replace")
if len(sys.argv) == 1:
    folder = tempfile.mkdtemp()
    if sys.platform == "win32":  # fala sintetizada do próprio Windows
        subprocess.run(["powershell", "-Command", "Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
                        "$f = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000, 'Sixteen', 'Mono');"
                        f"$s.SetOutputToWaveFile('{folder}\\fala.wav', $f); $s.Speak('We need more ships near the island, please help us now.'); $s.Dispose()"], check=True)
    for mode in ("normal", "leve", "leve-google"):
        subprocess.run([sys.executable, __file__, mode, folder], check=True, env={**os.environ, "RIKE_DIR": folder})
    sys.exit()
mode, folder = sys.argv[1:]
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import numpy as np, psutil, wave
from rike.engine import Offline, Recognizer, light_threads
light = mode != "normal"
recognizer = Recognizer(light)
offline = Offline(recognizer.gpu, light, later=mode == "leve-google")
memory = psutil.Process().memory_info().rss // 2**20
with wave.open(f"{folder}/fala.wav") as f:
    pcm = np.frombuffer(f.readframes(f.getnframes()), "int16").astype("float32") / 32768
def timed(fn):
    fn(); t = time.time(); out = fn(); return out, round(time.time() - t, 2)
(text, language), listening = timed(lambda: recognizer.transcribe(pcm, "en"))
print("MODELO", pathlib.Path(offline.path).name)
print(f"MODELO {mode}: memória {memory} MB, ouvir {listening}s, núcleos {light_threads()}/{os.cpu_count()}: {text}")
assert "ships" in text.lower() and "island" in text.lower()
for source, sentence in (("eng_Latn", text), ("tur_Latn", "Sağ taraftan gidelim, adada yardıma ihtiyacımız var."),
                         ("spa_Latn", "Necesitamos más barcos en la isla."), ("tur_Latn", "Dur, mermim bitti.")):
    out, seconds = timed(lambda: offline.translate(sentence, source, "por_Latn"))
    print(f"MODELO {mode}: {seconds}s {sentence} -> {out}")
    assert out
out = offline.translate("precisamos de ajuda na ilha", "por_Latn", "tur_Latn"); print(f"MODELO {mode}: resposta -> {out}")
