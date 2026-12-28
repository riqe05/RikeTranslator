"""Versão nova no GitHub: avisa e, se a pessoa pedir, baixa numa pasta ao lado e abre. A pasta atual não é mexida."""
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import threading
import zipfile
from pathlib import Path

from .config import HOME

REPO = "riqe05/RikeTranslator"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
SITE = f"https://github.com/{REPO}/".lower()
HERE = Path(__file__).resolve().parent.parent  # pasta "RikeTranslator vX.Y"
CURRENT = HOME / "versao.json"  # para onde a última atualização foi
LIMIT = 60_000_000  # bytes; o app tem menos de 1 MB


def numbers(version: str) -> tuple:
    parts = [int(p) if p.isdigit() else 0 for p in version.strip().lstrip("vV").split(".")]
    return tuple(parts + [0] * (3 - len(parts)))


def newer(release: dict, current: str):
    """(versão, página, arquivo) se a Release for mais nova; senão None. `arquivo` é (endereço, sha256) ou None."""
    tag, url = str(release.get("tag_name", "")), str(release.get("html_url", ""))
    if not url.lower().startswith(SITE) or numbers(tag) <= numbers(current):
        return None
    version, file = tag.lstrip("vV"), None
    for asset in release.get("assets") or []:
        address, digest = str(asset.get("browser_download_url", "")), str(asset.get("digest") or "")
        if (asset.get("name") == f"RikeTranslator-v{version}.zip" and address.lower().startswith(SITE)
                and digest.startswith("sha256:")):
            file = address, digest[7:].lower()
    return version, url, file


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


def download(address: str) -> bytes:
    import httpx
    data = bytearray()
    with httpx.stream("GET", address, timeout=20, follow_redirects=True) as r:
        r.raise_for_status()
        for part in r.iter_bytes():
            data += part
            if len(data) > LIMIT:
                raise ValueError("arquivo grande demais")
    return bytes(data)


def version_in(folder: Path) -> str:
    """Versão do app que está na pasta; vazio se não for uma pasta completa."""
    try:
        found = re.search(r'^__version__ *= *"([^"]+)"', (folder / "rike" / "__init__.py").read_text(encoding="utf-8"), re.M)
        return found.group(1) if found and (folder / "RikeTranslator.bat").exists() else ""
    except OSError:
        return ""


def install(version: str, address: str, sha256: str, parent: Path = HERE.parent, fetch=download) -> Path:
    """Baixa, confere e extrai em "RikeTranslator vX.Y", ao lado da pasta atual."""
    if not re.fullmatch(r"\d+(\.\d+){1,2}", version):
        raise ValueError("versão estranha")
    folder = parent / f"RikeTranslator v{version}"
    if version_in(folder) != version:
        if folder.exists():
            raise FileExistsError(f"a pasta {folder.name} já existe")
        data = fetch(address)
        if hashlib.sha256(data).hexdigest() != sha256:
            raise ValueError("o arquivo baixado não confere")
        half = parent / f"{folder.name}.baixando"
        shutil.rmtree(half, ignore_errors=True)
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                if sum(item.file_size for item in z.infolist()) > LIMIT:
                    raise ValueError("arquivo grande demais")
                for item in z.infolist():
                    if not item.filename.startswith(f"{folder.name}/") or ".." in Path(item.filename).parts:
                        raise ValueError("arquivo fora do lugar")
                z.extractall(half)
            if version_in(half / folder.name) != version:
                raise ValueError("faltam arquivos")
            (half / folder.name).rename(folder)  # só aparece com o nome certo depois de completa
        finally:
            shutil.rmtree(half, ignore_errors=True)
    CURRENT.write_text(json.dumps({"pasta": str(folder)}, ensure_ascii=False), encoding="utf-8")
    return folder


def replacement(current: str):
    """Pasta da versão mais nova já instalada pelo botão: um atalho antigo na área de trabalho continua servindo.
    Para voltar à versão anterior, basta apagar a pasta nova."""
    try:
        folder = Path(json.loads(CURRENT.read_text(encoding="utf-8"))["pasta"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return folder if folder != HERE and numbers(version_in(folder) or "0") > numbers(current) else None


def open_folder(folder: Path) -> None:
    """Abre o app daquela pasta. Ele espera este aqui fechar."""
    subprocess.Popen(["cmd", "/c", "RikeTranslator.bat"], cwd=folder, env={**os.environ, "RIKE_WAIT": "1"},
                     creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
