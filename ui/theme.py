"""Colour themes and the little CSS builders for Teto widget (bubble, typing box, corner buttons)."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor

from ui.fonts import scaled

THEMES = {
    "light": {   # cream box, dark text, no glow (the dark outline reads fine on light backgrounds)
        "bubble_bg": QColor(255, 248, 238, 215).name(QColor.HexArgb),
        "bubble_fg": "#2a2030",
        "input_bg": QColor(255, 248, 238, 190).name(QColor.HexArgb),
        "input_fg": "#2a2030",
        "font": 11,
        "glow": QColor(110, 155, 255, 0).name(QColor.HexArgb),
    },
    "dark": {    # dark glass box, light text, soft blue glow so the black outline stays visible
        "bubble_bg": QColor(30, 26, 46, 225).name(QColor.HexArgb),
        "bubble_fg": "#f1e9ff",
        "input_bg": QColor(42, 36, 66, 215).name(QColor.HexArgb),
        "input_fg": "#ffffff",
        "font": 11,
        "glow": QColor(120, 165, 255, 175).name(QColor.HexArgb),
    },
}


def system_theme() -> str:
    try:
        from PySide6.QtGui import QGuiApplication
        return "dark" if QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark else "light"
    except Exception:
        return "dark"


def rgba(c: QColor) -> str:
    return f"rgba({c.red()},{c.green()},{c.blue()},{c.alpha()})"


def build_css(st: dict) -> tuple[str, str]:
    fnt = scaled(int(st["font"]))
    bubble = (f"QLabel{{background:{rgba(QColor(st['bubble_bg']))};color:{QColor(st['bubble_fg']).name()};"
              f"border:1px solid rgba(0,0,0,170);border-radius:7px;padding:4px 7px;font-size:{fnt}px;}}")
    inp = (f"QLineEdit{{background:{rgba(QColor(st['input_bg']))};color:{QColor(st['input_fg']).name()};"
           f"border:1px solid rgba(0,0,0,150);border-radius:7px;padding:2px 7px;font-size:{fnt}px;}}"
           f"QLineEdit:focus{{border:1px solid rgba(0,0,0,230);}}")
    return bubble, inp


def btn_css(st: dict) -> str:
    bg, fg = QColor(st["input_bg"]), QColor(st["input_fg"])
    bg.setAlpha(max(bg.alpha(), 200))
    return (f"QToolButton{{background:{rgba(bg)};border:1px solid rgba(0,0,0,150);border-radius:5px;"
            f"color:{fg.name()};font-size:11px;padding:0px;}}QToolButton:hover{{border:1px solid rgba(0,0,0,235);}}")
