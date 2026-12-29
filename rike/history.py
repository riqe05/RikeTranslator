"""Lista de falas da tela Ao vivo. Com a tela dividida, há uma para o TeamSpeak e outra para o jogo."""
import re
from dataclasses import dataclass
from tkinter import font as tkfont

import customtkinter as ctk
from PIL import ImageTk

from . import nickname, theme
from .i18n import tr
from .tooltip import Balloon


@dataclass(eq=False)
class Line:
    when: str
    name: str
    text: str
    icon: str = ""  # "" voz, ✉ TeamSpeak, ✉ [Geral], ⚓ jogo
    source: str = ""  # frase original
    language: str = ""  # código do idioma original
    engine: str = ""  # quem traduziu: offline, google ou "" (frase pronta ou corrigida)
    who: tuple = ()  # chat do jogo: (número, nick lido)
    key: int = 0  # número na legenda
    marked: bool = False  # tem uma palavra de destaque
    busy: bool = False  # sendo traduzida de novo
    picture: object = None  # nick recortado do jogo


class History:
    def __init__(self, parent, app, empty: str, narrow: bool = False):
        self.app, self.narrow = app, narrow
        self.box = ctk.CTkTextbox(parent, fg_color="transparent", text_color=theme.SOFT, wrap="word",
                                  font=theme.font(14 if narrow else 15), height=80, width=100,
                                  scrollbar_button_color=theme.SELECTED, scrollbar_button_hover_color=theme.BORDER)
        self.box.pack(fill="both", expand=True)
        scale = self.scale = ctk.ScalingTracker.get_widget_scaling(parent)
        text = self.text = self.box._textbox  # colunas e letra grande: o CTkTextbox não deixa configurar
        if narrow:  # sem a hora: nome à esquerda e texto ao lado
            self.name_width, start = int(96 * scale), int(106 * scale)
            text.configure(tabs=(start, "left"))
        else:
            name_end, start = int(204 * scale), int(220 * scale)
            self.name_width = name_end - int(44 * scale)
            text.configure(tabs=(name_end, "right", start, "left"))
        self.start = start
        gap = int(7 * scale)
        text.tag_configure("row", lmargin2=start, rmargin=int(8 * scale), spacing1=gap, spacing3=gap)
        text.tag_configure("time", foreground=theme.MUTED, font=(theme.FAMILY, -int(12 * scale)))
        text.tag_configure("last", foreground=theme.TEXT, font=(theme.FAMILY, -int((18 if narrow else 23) * scale), "bold"))
        text.tag_configure("marked", foreground=theme.MARK)
        text.tag_configure("again", foreground="#5b5f63", font=(theme.FAMILY, -int(17 * scale), "bold"))
        text.tag_configure("hover", background="#1b1d1f")
        text.tag_configure("hot", foreground=theme.ACCENT)
        text.tag_lower("hover")
        self.name_font = tkfont.Font(parent, family=theme.FAMILY, size=-int((14 if narrow else 15) * scale), weight="bold")
        self.empty = theme.label(self.box, tr(empty), 14 if narrow else 16, theme.MUTED, justify="center",
                                 anchor="center", wraplength=230 if narrow else 480)
        self.empty.place(relx=0.5, rely=0.45, anchor="center")
        self.box.configure(state="disabled")
        self.lines: dict = {}  # marca da linha -> Line
        self.count = 0
        self.images: dict = {}  # (nick recortado, espaço) -> imagem; o Tk não guarda sozinho
        self.hover = self.job = self.balloon = None
        text.configure(cursor="arrow")
        text.bind("<Motion>", self._moved, add="+")
        text.bind("<Leave>", self._left, add="+")
        text.bind("<MouseWheel>", self._left, add="+")
        text.bind("<Destroy>", self._gone, add="+")
        text.bind("<ButtonRelease-1>", self._clicked, add="+")
        text.bind("<Button-3>", self._menu, add="+")

    def _fit(self, name: str) -> str:
        if self.name_font.measure(name) <= self.name_width:
            return name
        name = re.sub(r"\[[^\]]*\]\s*", "", name, count=1)  # sem espaço, sai a sigla do clã e fica o apelido
        if self.name_font.measure(name) <= self.name_width:
            return name
        while name and self.name_font.measure(name + "…") > self.name_width:
            name = name[:-1]
        return name.rstrip() + "…"

    # ---------- escrever ----------
    def write(self, line: Line, color: str) -> None:
        self.empty.place_forget()
        self.count += 1
        tag = f"r{self.count}"
        self.lines[tag] = line
        reading = self.hover is not None and self.text.yview()[1] < 0.99  # rolou para ler: não puxa para o fim
        self.text.tag_remove("last", "1.0", "end")
        self._put("end", tag, line, color, True)
        if not reading:
            self._unhover()
            self.text.see("end")

    def rewrite(self, line: Line, color: str) -> None:
        """Mostra de novo uma linha que mudou, no mesmo lugar."""
        for tag, known in self.lines.items():
            place = self.text.tag_ranges(tag)
            if known is line and place:
                self._unhover()
                begin = str(place[0])
                last = "last" in self.text.tag_names(f"{place[1]} - 2c")
                self.box.configure(state="normal")
                self.text.delete(*map(str, place))
                self._put(begin, tag, line, color, last)
                return

    def _put(self, where: str, tag: str, line: Line, color: str, last: bool) -> None:
        icon = "" if self.narrow and line.icon == "⚓" else line.icon  # o título da coluna já diz de onde vem
        box, name_tag = self.text, f"c{color}"
        box.tag_configure(name_tag, foreground=color, font=self.name_font)
        row = ("row", tag)
        style = row + ("last",) * last + ("marked",) * line.marked
        name = f"{icon} " if line.picture and icon else "" if line.picture else self._fit(f"{icon} {line.name}".strip())
        before = [] if self.narrow else [line.when, (*row, "time"), "\t", row]
        before += [name, (*row, name_tag)]
        parts = ["\t", row, line.text.replace("\n", " "), style]
        if self.app.can_retry(line):
            parts += ["  ", row, "…" if line.busy else "↻", (*row, "again")]
        self.box.configure(state="normal")
        box.mark_set("here", "end - 1c" if where == "end" else where)
        box.insert("here", *before)
        if line.picture:
            room = self.name_width - (self.name_font.measure(name) if name else 0)
            _picture, image = self.images.get((id(line.picture), room), (None, None))
            if image is None:  # o mesmo nick aparece muitas vezes: uma imagem serve para todas
                image = ImageTk.PhotoImage(nickname.fit(line.picture, int((20 if self.narrow else 22) * self.scale), room,
                                                        not self.narrow), master=box)
                self.images[id(line.picture), room] = line.picture, image
            spot = box.index("here")
            box.image_create("here", image=image, align="center")
            for name in row:
                box.tag_add(name, spot)
        box.insert("here", *parts, "\n", style)
        self.box.configure(state="disabled")
        for name in ("last", "marked", "again", "hot"):
            box.tag_raise(name)

    def bottom(self) -> None:
        self.text.see("end")

    # ---------- mouse ----------
    def _at(self, event) -> tuple:
        """(marca, em cima do ↻?) da linha embaixo do mouse."""
        index = self.text.index(f"@{event.x},{event.y}")
        place = self.text.dlineinfo(index)
        if not place or not place[1] <= event.y <= place[1] + place[3]:
            return None, False
        names = self.text.tag_names(index)
        tag = next((n for n in names if n in self.lines), None)
        spot = self.text.bbox(index)
        near = spot and spot[0] - 4 <= event.x <= spot[0] + spot[2] + 4
        return tag, bool(tag and "again" in names and near)

    def _moved(self, event) -> None:
        tag, again = self._at(event)
        if tag != self.hover:
            self._unhover()
            if tag:
                self.hover = tag
                place = self.text.tag_ranges(tag)
                self.text.tag_add("hover", *place)
                if spot := self.text.tag_nextrange("again", *place):
                    self.text.tag_add("hot", *spot)
                self.job = self.text.after(500, self._explain, tag)
        self.text.configure(cursor="hand2" if tag else "arrow")

    # com nome próprio: o Tk pode chamar uma função sem nome no lugar de outra que já foi apagada
    def _left(self, _event=None) -> None:
        self._unhover()

    def _gone(self, _event=None) -> None:
        self._unhover(False)

    def _unhover(self, alive: bool = True) -> None:
        if self.job and alive:
            self.text.after_cancel(self.job)
        if self.balloon:
            self.balloon.close()
        if self.hover and alive:
            self.text.tag_remove("hover", "1.0", "end")
            self.text.tag_remove("hot", "1.0", "end")
        self.hover = self.job = self.balloon = None

    def _explain(self, tag: str) -> None:
        if self.hover != tag or self.balloon:
            return
        self.job = None
        line, place = self.lines[tag], self.text.tag_ranges(tag)
        if not line.source or not place or not self.text.winfo_ismapped():
            return
        first, end = self.text.dlineinfo(place[0]), self.text.dlineinfo(f"{place[1]} - 2c")
        if not first:
            return
        bottom = end[1] + end[3] if end else self.text.winfo_height()
        rows = [(self.app.language_name(line.language), 11, theme.MUTED), (line.source, 14, theme.TEXT)]
        if self.app.can_retry(line):
            rows.append(("↻ " + self.app.retry_text(line), 12, theme.ACCENT))
        rows.append((tr("Clique para responder · botão direito para corrigir"), 11, theme.MUTED))
        top = self.text.winfo_rooty()
        self.balloon = Balloon(self.text, rows, self.text.winfo_rootx() + self.start, top + bottom + 2, top + first[1] - 2)

    def _clicked(self, event) -> None:
        tag, again = self._at(event)
        if not tag or self.text.tag_ranges("sel"):  # estava selecionando texto para copiar
            return
        line = self.lines[tag]
        self._unhover()
        if again:
            self.app.retry(line)
        else:
            self.app.reply_to(line)

    def _menu(self, event) -> None:
        tag, _again = self._at(event)
        if tag:
            line = self.lines[tag]
            self._unhover()
            self.app.line_menu(line, event.x_root, event.y_root)
