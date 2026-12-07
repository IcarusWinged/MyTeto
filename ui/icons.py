"""Pixel-art icons: tinting, enlarging and the icon+label row used in Settings."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget

from paths import ICON_DIR

ICON_FOR = {"Provider": "cloud", "API key": "key", "Custom URL": "globe", "Model": "chip", "Mode": "sun",
            "Answer box": "bubble", "Answer text": "letter", "Typing box": "keyboard", "Typing text": "letter",
            "Glow": "sparkle", "Text size": "letter", "Your name": "person", "Size": "size",
            "Font": "letter", "Character": "paw"}


def tinted_icon(name: str, color: QColor, scale: int = 1) -> QIcon:
    """Single-colour pixel icon recoloured to the box's text colour, so it fits both themes."""
    pm = QPixmap(str(ICON_DIR / f"{name}.png"))
    if pm.isNull():
        return QIcon()
    p = QPainter(pm)
    p.setCompositionMode(QPainter.CompositionMode_SourceIn)
    p.fillRect(pm.rect(), color)
    p.end()
    if scale > 1:
        pm = pm.scaled(pm.width() * scale, pm.height() * scale, Qt.KeepAspectRatio, Qt.FastTransformation)
    return QIcon(pm)


TAB_ICON = {"Model": "chip", "Look": "sparkle", "Character": "paw", "Chat": "bubble"}


def pixel_icon(name: str, scale: int = 2, light_ink: bool = False) -> QPixmap:
    """12x12 pixel-art icon, enlarged with nearest-neighbour so it stays crisp (light_ink: for dark backgrounds)."""
    pm = QPixmap(str(ICON_DIR / f"{name}.png"))
    if light_ink and not pm.isNull():
        img = pm.toImage()
        for x in range(img.width()):
            for y in range(img.height()):
                c = img.pixelColor(x, y)
                if c.alpha() and (c.red(), c.green(), c.blue()) == (42, 32, 48):   # the dark outline colour
                    img.setPixelColor(x, y, QColor(238, 231, 252, c.alpha()))
        pm = QPixmap.fromImage(img)
    return pm if pm.isNull() else pm.scaled(pm.width() * scale, pm.height() * scale, Qt.KeepAspectRatio, Qt.FastTransformation)


class IconLabel(QWidget):
    """Row label with its tiny pixel-art icon in front."""

    def __init__(self, text: str, icon: str | None = None):
        super().__init__()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        self.icon_name = icon or ICON_FOR.get(text, "")
        self.pic = QLabel()
        self.pic.setFixedWidth(24)
        lay.addWidget(self.pic)
        lay.addWidget(QLabel(text), 1)
        self.refresh(False)

    def refresh(self, dark: bool):
        pm = pixel_icon(self.icon_name, 2, dark)
        if not pm.isNull():
            self.pic.setPixmap(pm)
