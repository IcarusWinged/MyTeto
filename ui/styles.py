"""Stylesheets for the Settings panel and the chat window."""
from __future__ import annotations

from PySide6.QtGui import QColor

from paths import ICON_DIR
from ui.fonts import scaled
from ui.theme import rgba


def dialog_css(st: dict) -> str:
    card = QColor(st["bubble_bg"]); card.setAlpha(max(card.alpha(), 238))
    fg = QColor(st["bubble_fg"]); muted = QColor(fg); muted.setAlpha(150)
    fbg = QColor(st["input_bg"]); fbg.setAlpha(max(fbg.alpha(), 215))
    ffg = QColor(st["input_fg"])
    popup = QColor(fbg); popup.setAlpha(255)
    tone = "light" if ffg.lightness() > 128 else "dark"
    arrow = (ICON_DIR / f"arrow_{tone}.png").as_posix()               # open: points down
    arrow_closed = (ICON_DIR / f"arrow_left_{tone}.png").as_posix()   # closed: points left
    return f"""
    QFrame#card{{background:{rgba(card)};border:1px solid rgba(0,0,0,170);border-radius:14px;}}
    QLabel{{color:{fg.name()};font-size:11px;background:transparent;}}
    QLabel#title{{font-size:13px;font-weight:bold;}}
    QLabel#section{{color:{rgba(muted)};font-size:10px;font-weight:bold;}}
    QLabel#hint{{color:{rgba(muted)};font-size:10px;}}
    QLineEdit,QComboBox{{background:{rgba(fbg)};color:{ffg.name()};border:1px solid rgba(0,0,0,150);
        border-radius:8px;padding:3px 8px;font-size:11px;min-height:20px;}}
    QLineEdit:focus,QComboBox:focus{{border:1px solid rgba(0,0,0,235);}}
    QComboBox::drop-down{{border:none;width:22px;}}
    QComboBox::down-arrow{{image:url("{arrow_closed}");width:12px;height:12px;}}
    QComboBox::down-arrow:on{{image:url("{arrow}");}}
    QComboBox QAbstractItemView{{background:{rgba(popup)};color:{ffg.name()};border:1px solid rgba(0,0,0,150);
        selection-background-color:rgba(110,155,255,170);selection-color:{ffg.name()};outline:0;padding:2px;}}
    QPushButton{{background:{rgba(fbg)};color:{ffg.name()};border:1px solid rgba(0,0,0,150);
        border-radius:8px;padding:4px 12px;font-size:11px;}}
    QPushButton:hover{{border:1px solid rgba(0,0,0,235);}}
    QPushButton#primary{{background:rgba(110,155,255,235);color:#0b1030;font-weight:bold;}}
    QPushButton#tab{{background:transparent;border:1px solid rgba(0,0,0,0);border-radius:11px;padding:4px 8px;
        color:{rgba(muted)};font-weight:bold;}}
    QPushButton#tab:hover{{color:{fg.name()};}}
    QPushButton#tab:checked{{background:rgba(110,155,255,230);color:#0b1030;}}
    QPushButton#seg{{border-radius:0px;padding:4px 14px;}}
    QPushButton#seg:first{{border-top-left-radius:8px;border-bottom-left-radius:8px;}}
    QPushButton#seg:last{{border-top-right-radius:8px;border-bottom-right-radius:8px;}}
    QPushButton#seg:checked{{background:rgba(110,155,255,230);color:#0b1030;font-weight:bold;}}
    QToolButton#close{{background:transparent;color:{fg.name()};border:none;font-size:13px;}}
    QToolButton#close:hover{{color:#d33;}}
    QSlider::groove:horizontal{{height:4px;background:rgba(0,0,0,70);border-radius:2px;}}
    QSlider::sub-page:horizontal{{background:rgba(110,155,255,210);border-radius:2px;}}
    QSlider::handle:horizontal{{background:{fg.name()};width:12px;height:12px;margin:-4px 0;border-radius:6px;}}
    """


def chat_css(st: dict) -> str:
    """Settings-panel look + cozy message boxes (the user's in the typing-box colours, Teto's in the answer-box colours)."""
    fg = QColor(st["bubble_fg"])
    muted = QColor(fg)
    muted.setAlpha(150)
    mine = QColor(st["input_bg"])
    mine.setAlpha(max(mine.alpha(), 215))
    bot = QColor(st["bubble_bg"])
    bot.setAlpha(max(bot.alpha(), 238))
    return dialog_css(st) + f"""
    QFrame#msg_mine{{background:{rgba(mine)};border:1px solid rgba(0,0,0,120);border-radius:12px;}}
    QFrame#msg_bot{{background:{rgba(bot)};border:1px solid rgba(0,0,0,150);border-radius:12px;}}
    QLabel#msgname{{color:{rgba(muted)};font-size:10px;font-weight:bold;background:transparent;}}
    QWidget#msgs{{background:transparent;}}
    QScrollArea{{background:transparent;border:none;}}
    QTextBrowser{{background:transparent;border:none;font-size:{scaled(int(st["font"]))}px;color:{fg.name()};}}
    QScrollBar:vertical{{width:8px;background:transparent;margin:0;}}
    QScrollBar::handle:vertical{{background:rgba(0,0,0,70);border-radius:4px;min-height:24px;}}
    QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{{height:0;}}
    """
