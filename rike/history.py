"""Lista de falas da tela Ao vivo. Com a tela dividida, há uma para o TeamSpeak e outra para o jogo."""
import re
from tkinter import font as tkfont

import customtkinter as ctk

from . import theme
from .i18n import tr


class History:
    def __init__(self, parent, color_for, empty: str, narrow: bool = False):
        self.color_for, self.narrow = color_for, narrow
        self.box = ctk.CTkTextbox(parent, fg_color="transparent", text_color=theme.SOFT, wrap="word",
                                  font=theme.font(14 if narrow else 15), height=80, width=100,
                                  scrollbar_button_color=theme.SELECTED, scrollbar_button_hover_color=theme.BORDER)
        self.box.pack(fill="both", expand=True)
        scale = ctk.ScalingTracker.get_widget_scaling(parent)
        text = self.text = self.box._textbox  # colunas e letra grande: o CTkTextbox não deixa configurar
        if narrow:  # sem a hora: nome à esquerda e texto ao lado
            self.name_width, start = int(96 * scale), int(106 * scale)
            text.configure(tabs=(start, "left"))
        else:
            name_end, start = int(204 * scale), int(220 * scale)
            self.name_width = name_end - int(44 * scale)
            text.configure(tabs=(name_end, "right", start, "left"))
        gap = int(7 * scale)
        text.tag_configure("row", lmargin2=start, rmargin=int(8 * scale), spacing1=gap, spacing3=gap)
        text.tag_configure("time", foreground=theme.MUTED, font=(theme.FAMILY, -int(12 * scale)))
        text.tag_configure("last", foreground=theme.TEXT, font=(theme.FAMILY, -int((18 if narrow else 23) * scale), "bold"))
        self.name_font = tkfont.Font(parent, family=theme.FAMILY, size=-int((14 if narrow else 15) * scale), weight="bold")
        self.empty = theme.label(self.box, tr(empty), 14 if narrow else 16, theme.MUTED, justify="center",
                                 anchor="center", wraplength=230 if narrow else 480)
        self.empty.place(relx=0.5, rely=0.45, anchor="center")
        self.box.configure(state="disabled")

    def _fit(self, name: str) -> str:
        if self.name_font.measure(name) <= self.name_width:
            return name
        name = re.sub(r"\[[^\]]*\]\s*", "", name, count=1)  # sem espaço, sai a sigla do clã e fica o apelido
        if self.name_font.measure(name) <= self.name_width:
            return name
        while name and self.name_font.measure(name + "…") > self.name_width:
            name = name[:-1]
        return name.rstrip() + "…"

    def write(self, when: str, name: str, text: str, icon: str, color: str) -> None:
        self.empty.place_forget()
        if self.narrow and icon == "⚓":
            icon = ""  # o título da coluna já diz de onde vem
        self.box.configure(state="normal")
        box, tag = self.text, f"c{color}"
        box.tag_configure(tag, foreground=color, font=self.name_font)
        box.tag_remove("last", "1.0", "end")
        if not self.narrow:
            box.insert("end", when, ("row", "time"), "\t", "row")
        box.insert("end", self._fit(f"{icon} {name}".strip()), ("row", tag), "\t", "row",
                   text.replace("\n", " ") + "\n", ("row", "last"))
        box.tag_raise("last")
        self.box.configure(state="disabled")
        box.see("end")

    def bottom(self) -> None:
        self.text.see("end")
