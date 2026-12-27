"""Descobre quem está falando pelo plugin ClientQuery do TeamSpeak 3 (só no próprio PC)."""
import re
import socket
import threading
import time
from collections import deque

from .i18n import tr

_ESCAPES = {"s": " ", "p": "|", "/": "/", "\\": "\\", "n": "\n", "r": "\r", "t": "\t", "a": "", "b": "", "f": "", "v": ""}


def unescape(value: str) -> str:
    return re.sub(r"\\(.)", lambda m: _ESCAPES.get(m.group(1), m.group(1)), value)


def plain(message: str) -> str:
    """Tira as marcações do chat, como [URL] e [B]."""
    return re.sub(r"\[/?(url|b|i|u|s|color|size|img)(=[^\]]*)?\]", "", message, flags=re.I).strip()


def parse(line: str) -> dict:
    out = {}
    for part in line.split(" "):
        key, _, value = part.partition("=")
        out[key] = unescape(value)
    return out


class Speakers:
    """Intervalos de fala por pessoa, em time.monotonic(). Seguro entre threads."""

    def __init__(self):
        self._lock = threading.Lock()
        self._active: dict = {}
        self._past: deque = deque(maxlen=200)

    def start(self, name: str, now: float) -> None:
        with self._lock:
            self._active.setdefault(name, now)

    def stop(self, name: str, now: float) -> None:
        with self._lock:
            begin = self._active.pop(name, None)
            if begin is not None:
                self._past.append((name, begin, now))

    def clear(self) -> None:
        with self._lock:
            self._active.clear()
            self._past.clear()

    def now(self) -> frozenset:
        with self._lock:
            return frozenset(self._active)

    def between(self, begin: float, end: float) -> str:
        """Quem falou no trecho. Junta dois nomes se o segundo falou quase tanto quanto o primeiro."""
        total: dict = {}
        with self._lock:
            spans = list(self._past) + [(n, b, end) for n, b in self._active.items()]
        for name, b, e in spans:
            overlap = min(e, end) - max(b, begin)
            if overlap > 0:
                total[name] = total.get(name, 0) + overlap
        if not total:
            return ""
        ranked = sorted(total, key=total.get, reverse=True)
        if len(ranked) > 1 and total[ranked[1]] >= 0.6 * total[ranked[0]]:
            return f"{ranked[0]} + {ranked[1]}"
        return ranked[0]


class TS3Query(threading.Thread):
    def __init__(self, api_key: str, speakers: Speakers, on_status, on_person,
                 on_chat=lambda name, text: None, host="127.0.0.1", port=25639):
        super().__init__(daemon=True, name="ts3")
        self.api_key, self.speakers = api_key.strip(), speakers
        self.on_status, self.on_person, self.on_chat = on_status, on_person, on_chat
        self.address = (host, port)
        self.names: dict = {}
        self.me: set = set()
        self._halt = threading.Event()

    def stop(self) -> None:
        self._halt.set()

    def run(self) -> None:
        if not self.api_key:
            self.on_status(tr("Nomes e chat desligados: falta a chave do ClientQuery (Ajustes)."))
            return
        while not self._halt.is_set():
            try:
                self._session()
            except PermissionError:
                self.on_status(tr("O TeamSpeak recusou a chave do ClientQuery. Confira em Ajustes."))
                return
            except OSError:
                self.on_status(tr("Sem nomes: ative o plugin ClientQuery no TeamSpeak. Tentando de novo..."))
            self.speakers.clear()
            self._halt.wait(3)

    def _session(self) -> None:
        with socket.create_connection(self.address, timeout=3) as sock:
            self.names, self.me = {}, set()
            sock.settimeout(0.5)
            self._send(sock, f"auth apikey={self.api_key}")
            self._send(sock, "clientnotifyregister schandlerid=0 event=notifytalkstatuschange")
            self._send(sock, "clientnotifyregister schandlerid=0 event=notifytextmessage")
            self._send(sock, "whoami")
            self._send(sock, "clientlist")
            buffer, pinged, authenticated = b"", time.monotonic(), False
            while not self._halt.is_set():
                if time.monotonic() - pinged > 60:  # mantém a conexão e atualiza os nomes
                    pinged = time.monotonic()
                    self._send(sock, "whoami")
                    self._send(sock, "clientlist")
                try:
                    data = sock.recv(8192)
                except socket.timeout:
                    continue
                if not data:
                    raise ConnectionError("conexão fechada")
                buffer += data
                *lines, buffer = buffer.split(b"\n")
                for raw in lines:
                    line = raw.decode("utf-8", "replace").strip("\r ")
                    if not authenticated and line.startswith("error id="):
                        if not line.startswith("error id=0 "):
                            raise PermissionError(line)
                        authenticated = True  # a primeira resposta é a do "auth"
                        self.on_status(tr("Conectado ao TeamSpeak: mostrando os nomes."))
                    else:
                        self._line(sock, line)

    def _send(self, sock, command: str) -> None:
        sock.sendall((command + "\n").encode("utf-8"))

    def _line(self, sock, line: str) -> None:
        if line.startswith("notifytalkstatuschange "):
            event = parse(line)
            clid = event.get("clid", "")
            if clid in self.me:
                return  # a sua própria voz não sai nos seus fones
            name = self.names.get(clid)
            if name is None:
                self._send(sock, "clientlist")
                name = f"#{clid}"
            if event.get("status") == "1":
                self.speakers.start(name, time.monotonic())
            else:
                self.speakers.stop(name, time.monotonic())
                self.speakers.stop(f"#{clid}", time.monotonic())
        elif line.startswith("notifytextmessage "):
            event = parse(line)
            # 1 = privada, 2 = canal; as suas próprias mensagens ficam de fora
            if event.get("targetmode") in ("1", "2") and event.get("invokerid") not in self.me:
                text = plain(event.get("msg", ""))
                if text:
                    self.on_chat(event.get("invokername", ""), text)
        elif line.startswith("clid="):
            fields = parse(line)
            if "client_nickname" not in line:  # resposta do whoami
                self.me.add(fields["clid"])
                return
            for item in line.split("|"):
                person = parse(item)
                clid, name = person.get("clid"), person.get("client_nickname")
                if clid and name:
                    self.names[clid] = name
                    if clid not in self.me and person.get("client_type", "0") == "0":
                        self.on_person(name)
