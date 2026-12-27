"""Cores e peças do visual "Grafite"."""
import customtkinter as ctk

from .i18n import tr

BG, CARD, SELECTED, BORDER = "#16181d", "#20232a", "#333844", "#3a4050"
TEXT, MUTED, SOFT = "#eef0f4", "#9aa1ad", "#c3c9d3"
ACCENT, ACCENT_HOVER, ON_ACCENT = "#60cdff", "#8bd9ff", "#06222e"
GREEN, RED = "#6ddc8b", "#ff6b6b"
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


def menu(parent, values, current, on_change, **kw):
    """Lista de opções que mostra o texto traduzido e devolve o valor guardado."""
    names = {tr(v): v for v in values}
    kw.setdefault("height", 30)
    widget = ctk.CTkOptionMenu(parent, values=list(names), command=lambda shown: on_change(names[shown]),
                               corner_radius=8, font=font(14), dropdown_font=font(13), fg_color=CARD,
                               button_color=CARD, button_hover_color=SELECTED, text_color=TEXT,
                               dropdown_fg_color=CARD, dropdown_hover_color=SELECTED, dropdown_text_color=TEXT,
                               dynamic_resizing=False, **kw)
    widget.set(tr(current))
    return widget


def entry(parent, variable=None, **kw):
    kw.setdefault("fg_color", CARD)
    return ctk.CTkEntry(parent, textvariable=variable, corner_radius=10, border_color=BORDER,
                        border_width=1, text_color=TEXT, placeholder_text_color=MUTED, font=font(14), **kw)


def switch(parent, text, variable, command):
    return ctk.CTkSwitch(parent, text=text, variable=variable, command=command, font=font(13), text_color=TEXT,
                         progress_color=ACCENT, button_color=TEXT, button_hover_color=SOFT, fg_color=BORDER)
