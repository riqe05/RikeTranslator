"""Reconhecimento (Whisper) e tradução (NLLB no PC, ou Google)."""
import threading
import time

from .config import BY_CODE, HOME

MODELS = HOME / "modelos"
NLLB = "OpenNMT/nllb-200-distilled-1.3B-ct2-int8"


class Recognizer:
    def __init__(self):
        import ctranslate2
        from faster_whisper import WhisperModel
        self.gpu = ctranslate2.get_cuda_device_count() > 0
        options = {"device": "cuda", "compute_type": "int8_float16"} if self.gpu else {"device": "cpu", "compute_type": "int8"}
        self.model = WhisperModel("large-v3-turbo" if self.gpu else "small", download_root=str(MODELS), **options)

    def transcribe(self, pcm, language=None) -> tuple:
        """(texto, código do idioma). Descarta o que o Whisper "inventa" em ruído."""
        segments, info = self.model.transcribe(pcm, language=language, beam_size=1, temperature=0.0, vad_filter=True,
                                               condition_on_previous_text=False, without_timestamps=True)
        text = " ".join(s.text.strip() for s in segments
                        if s.compression_ratio < 2.4 and s.avg_logprob > -1.0
                        and not (s.no_speech_prob > 0.6 and s.avg_logprob < -0.7))
        return text.strip(), info.language


class Offline:
    def __init__(self, gpu: bool):
        import ctranslate2
        from huggingface_hub import snapshot_download
        from tokenizers import Tokenizer
        path = snapshot_download(NLLB, cache_dir=str(MODELS))
        self.tokenizer = Tokenizer.from_file(f"{path}/tokenizer.json")
        self.model = ctranslate2.Translator(path, device="cuda" if gpu else "cpu",
                                            compute_type="int8_float16" if gpu else "int8")
        self.lock = threading.Lock()

    def translate(self, text: str, source: str, target: str) -> str:
        """`source` e `target` são códigos NLLB, como "tur_Latn"."""
        tokens = [source, *self.tokenizer.encode(text, add_special_tokens=False).tokens, "</s>"]
        with self.lock:
            result = self.model.translate_batch([tokens], target_prefix=[[target]], beam_size=2,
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

    def translate(self, text: str, source: str, target: str, engine: str = "offline", final: bool = True) -> str:
        if source == target:
            return text
        if engine == "google" and final and time.monotonic() >= self.blocked_until:
            try:
                if out := self.web(text, source, target).strip():
                    return out
            except Exception as e:
                print(f"[google] {type(e).__name__}")
                self.blocked_until = time.monotonic() + 300
        nllb = lambda code: BY_CODE.get(code, BY_CODE["en"])[1]
        return self.offline.translate(text, nllb(source), nllb(target))
