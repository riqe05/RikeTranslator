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


UNKNOWN = "\0#"  # começo do rótulo de quem ainda não tem nome


class Speakers:
    """Intervalos de fala por pessoa, em time.monotonic(). Seguro entre threads."""

    ENDLESS = 15.0  # s falando sem parar: microfone aberto ou aviso de parada perdido

    def __init__(self):
        self._lock = threading.Lock()
        self.doubts = 0  # frases com mais de um microfone aberto
        self._active: dict = {}
        self._past: deque = deque(maxlen=200)
        self._alias: dict = {}  # "#aba.número" -> nome, quando o nome chega depois da fala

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

    def rename(self, label: str, name: str) -> None:
        with self._lock:
            self._alias[label] = name

    def now(self) -> frozenset:
        with self._lock:
            return frozenset(self._alias.get(n, n) for n in self._active)

    def endless(self, now: float) -> frozenset:
        with self._lock:
            return frozenset(self._alias.get(n, n) for n, begin in self._active.items() if now - begin > self.ENDLESS)

    def between(self, begin: float, end: float, ignored=()) -> str:
        """Quem disse a frase: um nome só. Com mais de um microfone aberto, vale quem começou junto com ela, e não quem
        já estava com o microfone aberto. Quem "fala" sem parar só leva o crédito quando ninguém mais falou."""
        total: dict = {}
        opened: dict = {}  # quando o microfone abriu, o mais perto do começo da frase
        endless = set()
        with self._lock:
            spans = [(self._alias.get(n, n), b, e) for n, b, e in
                     [*self._past, *((n, b, end) for n, b in self._active.items())]]
        for name, b, e in spans:
            overlap = min(e, end) - max(b, begin)
            if overlap > 0 and name not in ignored:
                total[name] = total.get(name, 0) + overlap
                opened[name] = min(opened.get(name, 1e9), abs(b - begin))
                if end - b > self.ENDLESS:
                    endless.add(name)
        others = {n: t for n, t in total.items() if n not in endless}
        if others and max(others.values()) >= 0.4 * (end - begin):
            total = others
        total = {n: t for n, t in total.items() if not n.startswith(UNKNOWN)}  # número não ajuda ninguém
        if not total:
            return ""
        most = max(total.values())
        rivals = [n for n, t in total.items() if t >= 0.6 * most]
        if len(rivals) > 1:
            self.doubts += 1
        # abriram quase juntos (0,3 s): vale quem falou mais
        return min(rivals, key=lambda n: (round(opened[n] / 0.3), -total[n]))


class TS3Query(threading.Thread):
    def __init__(self, api_key: str, speakers: Speakers, on_status, on_person,
                 on_chat=lambda name, text, general, poke=False: None, host="127.0.0.1", port=25639):
        super().__init__(daemon=True, name="ts3")
        self.api_key, self.speakers = api_key.strip(), speakers
        self.on_status, self.on_person, self.on_chat = on_status, on_person, on_chat
        self.address = (host, port)
        self._reset()
        self._halt = threading.Event()

    def _reset(self) -> None:
        """Cada aba de servidor do TeamSpeak tem os seus números; tudo aqui é guardado por aba."""
        self.names: dict = {}    # aba -> {número: nome}
        self.robots: dict = {}   # aba -> números que são programas do servidor, e não pessoas
        self.me: dict = {}       # aba -> o seu número
        self.talking: dict = {}  # (aba, número) -> (nome no começo da fala, quando começou)
        self.asked: dict = {}    # aba -> quando a última lista foi pedida
        self.selected = ""       # aba informada na conexão
        self.used = ""           # aba escolhida com "use"
        self.warned: set = set()
        self.pending: deque = deque()  # (aba, comando) à espera de resposta, na ordem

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
            self._reset()
            sock.settimeout(0.5)
            self._send(sock, f"auth apikey={self.api_key}")
            for event in ("notifytalkstatuschange", "notifytextmessage", "notifyclientpoke", "notifyconnectstatuschange"):
                self._send(sock, f"clientnotifyregister schandlerid=0 event={event}")
            self._list(sock, "")
            buffer, pinged, authenticated = b"", time.monotonic(), False
            while not self._halt.is_set():
                now = time.monotonic()
                if now - pinged > 60:  # mantém a conexão e atualiza os nomes
                    pinged = now
                    for tab in list(self.names) or [""]:
                        self._list(sock, tab)
                else:
                    for tab in self._long_talk(now):
                        self._list(sock, tab, " -voice")  # confere se ainda está falando mesmo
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
                        self.on_status(tr("Conectado"))
                    self._line(sock, line)

    def _send(self, sock, command: str, tab: str = "") -> None:
        self.pending.append((tab, command))
        sock.sendall((command + "\n").encode("utf-8"))

    def _list(self, sock, tab: str, extra: str = "") -> None:
        """Pede o seu número e a lista de pessoas da aba. Sem `tab`, vale a que o TeamSpeak escolheu."""
        self.asked[tab or self.selected] = time.monotonic()
        if tab and tab != (self.used or self.selected):
            self.used = tab
            self._send(sock, f"use schandlerid={tab}", tab)
        self._send(sock, "whoami", tab)
        self._send(sock, "clientlist" + extra, tab)

    def _long_talk(self, now: float) -> set:
        return {tab for (tab, _clid), (_name, begin) in self.talking.items()
                if now - begin > 5 and now - self.asked.get(tab, 0) > 5}

    def _finish(self, key: tuple) -> None:
        name, _begin = self.talking.pop(key, (None, 0))
        if name is not None:  # o nome de quando começou: a pessoa pode ter trocado de apelido
            self.speakers.stop(name, time.monotonic())

    def _check_talking(self, tab: str, people: dict) -> None:
        """Solta quem saiu ou já parou de falar sem o aviso ter chegado."""
        for key, (_name, begin) in list(self.talking.items()):
            if key[0] == tab and begin < self.asked.get(tab, 0) - 1 and (
                    key[1] not in people or people[key[1]].get("client_flag_talking") == "0"):
                self._finish(key)

    def _answered(self, line: str) -> None:
        """Fim da resposta de um comando."""
        tab, command = self.pending.popleft() if self.pending else ("", "")
        if line.startswith("error id=0 "):
            return
        if not command.startswith("auth"):
            print(f"[teamspeak] {command}: {line[:120]}")
        if command.startswith("use "):  # aba fechada: as próximas respostas seriam de outra
            self.used = ""
            self.pending = deque(("?" if t == tab else t, c) for t, c in self.pending)

    def _line(self, sock, line: str) -> None:
        if line.startswith("error id="):
            self._answered(line)
        elif line.startswith("selected schandlerid="):
            if not self.selected:
                self.selected = line.partition("=")[2].strip()
        elif line.startswith("notifytalkstatuschange "):
            event = parse(line)
            clid, tab = event.get("clid", ""), event.get("schandlerid", "") or self.selected
            if self.me.get(tab) == clid:
                return  # a sua própria voz não sai nos seus fones
            name = self.names.get(tab, {}).get(clid)
            if name is None:
                name = f"{UNKNOWN}{tab}.{clid}"
                if time.monotonic() - self.asked.get(tab, 0) > 2:
                    self._list(sock, tab)
            self._finish((tab, clid))
            if event.get("status") == "1":
                self.talking[tab, clid] = name, time.monotonic()
                self.speakers.start(name, time.monotonic())
        elif line.startswith("notifyconnectstatuschange "):
            event = parse(line)  # entrou noutro servidor: os números mudam de dono
            tab = event.get("schandlerid", "")
            self.names.pop(tab, None)
            if event.get("status") == "connection_established":
                self._list(sock, tab)
        elif line.startswith("notifytextmessage "):
            event = parse(line)
            # 1 = privada, 2 = canal, 3 = geral do servidor; as suas próprias mensagens ficam de fora
            tab, mode, writer = event.get("schandlerid", "") or self.selected, event.get("targetmode"), event.get("invokerid")
            if mode not in ("1", "2", "3") or writer == self.me.get(tab):
                return
            if mode == "3" and (writer in ("", "0", None) or writer in self.robots.get(tab, ())
                                or "serveradmin" in (event.get("invokeruid"), event.get("invokername"))):
                return  # aviso do próprio servidor
            text = plain(event.get("msg", ""))
            if text:
                self.on_chat(event.get("invokername", ""), text, mode == "3")
        elif line.startswith("notifyclientpoke "):
            event = parse(line)
            text = plain(event.get("msg", ""))  # poke sem mensagem: não há o que traduzir
            if text and event.get("invokerid") != self.me.get(event.get("schandlerid", "") or self.selected):
                self.on_chat(event.get("invokername", ""), text, False, True)
        elif line.startswith("clid="):
            tab = (self.pending[0][0] if self.pending else "") or self.selected
            if tab == "?":
                return
            if "client_nickname" not in line:  # resposta do whoami
                self.me[tab] = parse(line)["clid"]
                return
            people = {p["clid"]: p for p in map(parse, line.split("|")) if p.get("clid")}
            self._check_talking(tab, people)
            self.names[tab] = {clid: p["client_nickname"] for clid, p in people.items() if p.get("client_nickname")}
            self.robots[tab] = {clid for clid, p in people.items() if p.get("client_type") == "1"}
            missing = [c for t, c in self.talking if t == tab and c not in people]
            if missing and tab not in self.warned:  # ajuda a descobrir por que um nome não apareceu
                self.warned.add(tab)
                print(f"[teamspeak] aba {tab}: {len(missing)} falando fora da lista de {len(people)} pessoas")
            for clid, name in self.names[tab].items():
                self.speakers.rename(f"{UNKNOWN}{tab}.{clid}", name)
                if clid != self.me.get(tab) and people[clid].get("client_type", "0") == "0":
                    self.on_person(name)
