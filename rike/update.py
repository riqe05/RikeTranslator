"""Pergunta ao GitHub se existe versão mais nova. Só avisa; nada é baixado sozinho."""
import threading

REPO = "riqe05/RikeTranslator"
API = f"https://api.github.com/repos/{REPO}/releases/latest"


def numbers(version: str) -> tuple:
    parts = [int(p) if p.isdigit() else 0 for p in version.strip().lstrip("vV").split(".")]
    return tuple(parts + [0] * (3 - len(parts)))


def newer(release: dict, current: str):
    """(versão, endereço) se a Release for mais nova; senão None."""
    tag, url = str(release.get("tag_name", "")), str(release.get("html_url", ""))
    if not url.lower().startswith(f"https://github.com/{REPO}/".lower()) or numbers(tag) <= numbers(current):
        return None
    return tag.lstrip("vV"), url


def check(current: str, on_found) -> None:
    def run():
        try:
            import httpx
            r = httpx.get(API, timeout=6, headers={"Accept": "application/vnd.github+json"})
            r.raise_for_status()
            if found := newer(r.json(), current):
                on_found(*found)
        except Exception as e:
            print(f"[versão] {type(e).__name__}")

    threading.Thread(target=run, daemon=True, name="update").start()
