"""Reconhecimento (Whisper) e tradução (NLLB no PC, ou Google)."""
import os
import threading
import time

from .config import BY_CODE, HOME

MODELS = HOME / "modelos"
NLLB = "OpenNMT/nllb-200-distilled-1.3B-ct2-int8"
NLLB_LIGHT = "skywood/nllb-200-distilled-600M-ct2-int8"
NLLB_LIGHT_REVISION = "e114450981f0bf7792f2d00fe81a4d3c1ce05695"  # versão conferida


def light_threads() -> int:
    """Metade dos núcleos, no máximo 4: o resto fica para o jogo."""
    return max(1, min(4, (os.cpu_count() or 2) // 2))


def device_options(gpu: bool, light: bool) -> dict:
    import ctranslate2
    if gpu:
        known = ctranslate2.get_supported_compute_types("cuda")
        best = next((t for t in ("int8_float16", "int8_float32", "int8") if t in known), "default")
        return {"device": "cuda", "compute_type": best}
    return {"device": "cpu", "compute_type": "int8"}


class Recognizer:
    def __init__(self, light: bool = False):
        import ctranslate2
        from faster_whisper import WhisperModel
        self.gpu = ctranslate2.get_cuda_device_count() > 0
        size = ("small" if light else "large-v3-turbo") if self.gpu else ("base" if light else "small")
        self.model = WhisperModel(size, download_root=str(MODELS), cpu_threads=light_threads() if light else 0,
                                  **device_options(self.gpu, light))

    def transcribe(self, pcm, language=None) -> tuple:
        """(texto, código do idioma). Descarta o que o Whisper "inventa" em ruído."""
        segments, info = self.model.transcribe(pcm, language=language, beam_size=1, temperature=0.0, vad_filter=True,
                                               condition_on_previous_text=False, without_timestamps=True)
        text = " ".join(s.text.strip() for s in segments
                        if s.compression_ratio < 2.4 and s.avg_logprob > -1.0
                        and not (s.no_speech_prob > 0.6 and s.avg_logprob < -0.7))
        return text.strip(), info.language


class Offline:
    def __init__(self, gpu: bool, light: bool = False, later: bool = False):
        """`later`: baixa agora, mas só ocupa memória se for preciso (Google ligado no modo leve)."""
        from huggingface_hub import snapshot_download
        self.path = snapshot_download(NLLB_LIGHT if light else NLLB, cache_dir=str(MODELS),
                                      revision=NLLB_LIGHT_REVISION if light else None)
        self.gpu, self.light = gpu, light
        self.lock = threading.Lock()
        self.model = self.tokenizer = None
        if not later:
            self._load()

    def _load(self) -> None:
        import ctranslate2
        from tokenizers import Tokenizer
        self.tokenizer = Tokenizer.from_file(f"{self.path}/tokenizer.json")
        self.model = ctranslate2.Translator(self.path, intra_threads=light_threads() if self.light else 0,
                                            **device_options(self.gpu, self.light))

    def translate(self, text: str, source: str, target: str) -> str:
        """`source` e `target` são códigos NLLB, como "tur_Latn"."""
        with self.lock:
            if self.model is None:
                self._load()
            tokens = [source, *self.tokenizer.encode(text, add_special_tokens=False).tokens, "</s>"]
            result = self.model.translate_batch([tokens], target_prefix=[[target]], beam_size=1 if self.light else 2,
                                                max_decoding_length=200, no_repeat_ngram_size=3)
        words = result[0].hypotheses[0][1:]
        return self.tokenizer.decode([self.tokenizer.token_to_id(t) for t in words], skip_special_tokens=True).strip()


def google(text: str, source: str, target: str) -> str:
    import httpx
    r = httpx.get("https://translate.googleapis.com/translate_a/single", timeout=3,
                  params={"client": "gtx", "sl": source, "tl": target, "dt": "t", "q": text})
    r.raise_for_status()
    return "".join(p[0] for p in r.json()[0] if p and p[0])


class Translator:
    """Com "google", as frases finais vão para a web e o modelo do PC é a reserva."""

    def __init__(self, offline, web=google):
        self.offline, self.web, self.blocked_until = offline, web, 0.0
        self.failures = 0

    def translate(self, text: str, source: str, target: str, engine: str = "offline", final: bool = True) -> str:
        if source == target:
            return text
        if engine == "google" and final and time.monotonic() >= self.blocked_until:
            if out := self._online(text, source, target):
                return out
        return self._on_pc(text, source, target)

    def _online(self, text: str, source: str, target: str) -> str:
        """Tenta duas vezes. Se falhar, o PC assume por 20 s; só depois de falhar muito é que chega a 5 minutos."""
        for attempt in (1, 2):
            began = time.monotonic()
            try:
                out = self.web(text, source, target).strip()
                self.failures = 0
                return out
            except Exception as e:
                print(f"[google] {type(e).__name__}")
                if attempt == 1 and time.monotonic() - began < 1:  # demorou: tentar de novo atrasaria a legenda
                    time.sleep(0.4)
                    continue
                break
        self.failures += 1
        self.blocked_until = time.monotonic() + min(300, 20 * 3 ** (self.failures - 1))
        return ""

    def _on_pc(self, text: str, source: str, target: str) -> str:
        nllb = lambda code: BY_CODE.get(code, BY_CODE["en"])[1]
        return self.offline.translate(text, nllb(source), nllb(target))
