"""Bundled pixel fonts: load them once and switch the application font."""
from __future__ import annotations

from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import QApplication

from paths import FONT_DIR

PIXEL_FONTS = ("Pixelify Sans", "Silkscreen", "VT323")   # bundled, SIL Open Font License
DEFAULT_FONT = "Pixelify Sans"
SYSTEM_FONT = "System default"


_SYSTEM_QFONT: QFont | None = None
_FONTS_LOADED = False


def apply_app_font(family: str):
    """Bundled pixel fonts are loaded from assets/fonts (nothing to install); 'System default' restores the OS font."""
    global _SYSTEM_QFONT, _FONTS_LOADED
    app = QApplication.instance()
    if not _FONTS_LOADED:
        _SYSTEM_QFONT = QFont(app.font())
        for f in sorted(FONT_DIR.glob("*.ttf")):
            QFontDatabase.addApplicationFont(str(f))
        _FONTS_LOADED = True
    if family == SYSTEM_FONT or family not in QFontDatabase.families():
        app.setFont(_SYSTEM_QFONT)
    else:
        f = QFont(family)
        f.setPointSize(_SYSTEM_QFONT.pointSize())
        app.setFont(f)


SIZE_BOOST = {"VT323": 1.4}     # some pixel fonts have a tiny x-height: scale the text size so they read like the others


def scaled(px: int) -> int:
    """Text size in px adjusted for the font currently set on the application."""
    return round(px * SIZE_BOOST.get(QApplication.font().family(), 1.0))
