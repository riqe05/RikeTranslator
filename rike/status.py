"""As três bolinhas da lateral: Voz do TS3, Nomes do TS3 e Chat do jogo."""
import customtkinter as ctk

from . import theme
from .i18n import tr

PARTS = {"voice": "Voz do TS3", "names": "Nomes do TS3", "game": "Chat do jogo"}
COLORS = {"on": theme.GREEN, "bad": theme.RED, "off": "#6c7073", "wait": theme.ACCENT}


class StatusPanel:
    def __init__(self, parent, states: dict):
        self.rows = {}
        box = ctk.CTkFrame(parent, fg_color="transparent")
        box.pack(side="bottom", fill="x", padx=(22, 8))
        for part, title in PARTS.items():
            row = ctk.CTkFrame(box, fg_color="transparent")
            row.pack(fill="x", pady=(0, 6))
            dot = theme.label(row, "●", 13, height=17)
            dot.pack(side="left", anchor="n")
            words = ctk.CTkFrame(row, fg_color="transparent")
            words.pack(side="left", padx=(7, 0))
            theme.label(words, tr(title), 13, height=17).pack(anchor="w")
            note = theme.label(words, "", 11, theme.MUTED, height=14, wraplength=156)
            note.pack(anchor="w")
            self.rows[part] = dot, note
            self.show(part, *states[part])

    def show(self, part: str, note: str, state: str) -> None:
        dot, label = self.rows[part]
        dot.configure(text_color=COLORS.get(state, COLORS["off"]))
        label.configure(text=note[:110])
