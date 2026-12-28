"""Cores e peças do visual "Painel lateral"."""
import sys

import customtkinter as ctk

from .i18n import tr

BG, SIDE, CARD, SELECTED, BORDER = "#121314", "#191b1d", "#1f2123", "#2b2e31", "#3a3e42"
TEXT, MUTED, SOFT = "#f2f1ee", "#a3a5a4", "#c9cac7"
ACCENT, ACCENT_HOVER, ON_ACCENT = "#ff9a62", "#ffb489", "#2b1206"
GREEN, RED = "#79d995", "#ff6b6b"
MARK = ACCENT  # frases em destaque
FAMILY = "Segoe UI"


def font(size=14, bold=False):
    return ctk.CTkFont(family=FAMILY, size=size, weight="bold" if bold else "normal")


def label(parent, text="", size=14, color=TEXT, bold=False, **kw):
    kw.setdefault("anchor", "w")
    kw.setdefault("justify", "left")
    return ctk.CTkLabel(parent, text=text, font=font(size, bold), text_color=color, **kw)


def button(parent, text, command, primary=False, **kw):
    kw.setdefault("height", 34)
    kw.setdefault("width", 90)
    return ctk.CTkButton(parent, text=text, command=command, corner_radius=9, font=font(14, primary),
                         fg_color=ACCENT if primary else SELECTED, text_color=ON_ACCENT if primary else TEXT,
                         hover_color=ACCENT_HOVER if primary else BORDER, **kw)


class Menu(ctk.CTkOptionMenu):
    """No Windows, às vezes chega um "item escolhido" sem o menu ter sido aberto
    (ao trocar de janela), e a opção mudava sozinha. Só vale depois de um clique."""

    opened = False

    def _open_dropdown_menu(self):
        self.opened = True
        super()._open_dropdown_menu()  # no Windows só volta quando o menu fecha
        if sys.platform == "win32" and self.winfo_exists():
            self.after(400, self._forget)

    def _forget(self):
        self.opened = False

    def _dropdown_callback(self, value):
        if self.opened:
            self.opened = False
            super()._dropdown_callback(value)


def menu(parent, values, current, on_change, color=CARD, **kw):
    """Lista de opções que mostra o texto traduzido e devolve o valor guardado."""
    names = {tr(v): v for v in values}
    kw.setdefault("height", 32)
    kw.setdefault("font", font(14))
    widget = Menu(parent, values=list(names), command=lambda shown: on_change(names[shown]),
                  corner_radius=8, dropdown_font=font(13), fg_color=color,
                  button_color=color, button_hover_color=BORDER if color == SELECTED else SELECTED, text_color=TEXT,
                  dropdown_fg_color=CARD, dropdown_hover_color=SELECTED, dropdown_text_color=TEXT,
                  dynamic_resizing=False, **kw)
    widget.set(tr(current))
    return widget


def entry(parent, variable=None, **kw):
    kw.setdefault("fg_color", CARD)
    kw.setdefault("border_width", 1)
    return ctk.CTkEntry(parent, textvariable=variable, corner_radius=10, border_color=BORDER,
                        text_color=TEXT, placeholder_text_color=MUTED, font=font(14), **kw)


def switch(parent, text, variable, command):
    return ctk.CTkSwitch(parent, text=text, variable=variable, command=command, font=font(14), text_color=TEXT,
                         progress_color=ACCENT, button_color=TEXT, button_hover_color=SOFT, fg_color=BORDER)
