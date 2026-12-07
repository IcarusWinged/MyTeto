"""Colour picking widgets: popup with presets, swatch button, swatch + opacity slider."""
from __future__ import annotations

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QSlider, QVBoxLayout, QWidget

from ui.theme import rgba

PRESETS = ["#fff8ee", "#ffd9f2", "#cfe4ff", "#d4f5df", "#fff2b8", "#e6d9ff",
           "#2a2040", "#1b1e2e", "#101418", "#4a1a5c", "#2a2030", "#ffffff"]


class ColorPopup(QFrame):
    """Small popup picker: preset swatches, hex box and (optionally) an opacity slider."""

    def __init__(self, button: "ColorButton"):
        super().__init__(button, Qt.Popup)
        self.b = button
        self.setObjectName("pop")
        self.setStyleSheet("QFrame#pop{background:rgba(250,246,255,250);border:1px solid rgba(0,0,0,170);"
                           "border-radius:10px;} QLabel{color:#2a2030;font-size:10px;}"
                           "QLineEdit{background:white;color:#2a2030;border:1px solid rgba(0,0,0,120);"
                           "border-radius:6px;padding:2px 6px;font-size:11px;}")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 10, 10, 10)
        grid = QGridLayout()
        grid.setSpacing(5)
        for i, c in enumerate(PRESETS):
            sw = QPushButton()
            sw.setFixedSize(22, 22)
            sw.setCursor(Qt.PointingHandCursor)
            sw.setStyleSheet(f"background:{c};border:1px solid rgba(0,0,0,140);border-radius:11px;")
            sw.clicked.connect(lambda _=False, col=c: self._set_rgb(col))
            grid.addWidget(sw, i // 6, i % 6)
        lay.addLayout(grid)
        self.hex = QLineEdit(button.color.name())
        self.hex.setMaxLength(9)
        self.hex.editingFinished.connect(lambda: self._set_rgb(self.hex.text()))
        lay.addWidget(self.hex)
        self.alpha = None
        if button.alpha:
            lay.addWidget(QLabel("opacity"))
            self.alpha = QSlider(Qt.Horizontal, minimum=0, maximum=255, value=button.color.alpha())
            self.alpha.valueChanged.connect(self._set_alpha)
            lay.addWidget(self.alpha)

    def _set_rgb(self, text):
        c = QColor(text)
        if c.isValid():
            c.setAlpha(self.b.color.alpha())
            self.b.set_color(c, True)
            self.hex.setText(c.name())

    def _set_alpha(self, v):
        c = QColor(self.b.color)
        c.setAlpha(v)
        self.b.set_color(c, True)


class ColorButton(QPushButton):
    changed = Signal()

    def __init__(self, color: str, alpha=False):
        super().__init__()
        self.alpha = alpha
        self.setFixedSize(64, 24)
        self.setCursor(Qt.PointingHandCursor)
        self.set_color(color)
        self.clicked.connect(self._open)

    def set_color(self, color, notify=False):
        self.color = QColor(color)
        self.setStyleSheet(f"QPushButton{{background:{rgba(self.color)};border:1px solid rgba(0,0,0,170);"
                           f"border-radius:12px;}}QPushButton:hover{{border:2px solid rgba(0,0,0,235);}}")
        if notify:
            self.changed.emit()

    def _open(self):
        pop = ColorPopup(self)
        pop.move(self.mapToGlobal(QPoint(0, self.height() + 4)))
        pop.show()

    def value(self):
        return self.color.name(QColor.HexArgb if self.alpha else QColor.HexRgb)


class ColorOpacity(QWidget):
    """A color swatch plus a 0-100 % opacity slider; value() is an #AARRGGBB string."""

    changed = Signal()

    def __init__(self, argb: str):
        super().__init__()
        c = QColor(argb)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        self.btn = ColorButton(c.name(QColor.HexRgb))
        self.btn.changed.connect(self.changed)
        self.slider = QSlider(Qt.Horizontal, minimum=0, maximum=100, value=round(c.alpha() * 100 / 255))
        self.label = QLabel(f"{self.slider.value()}%")
        self.label.setFixedWidth(36)
        self.slider.valueChanged.connect(lambda v: (self.label.setText(f"{v}%"), self.changed.emit()))
        lay.addWidget(self.btn)
        lay.addWidget(self.slider, 1)
        lay.addWidget(self.label)

    def set_value(self, argb: str):
        c = QColor(argb)
        self.btn.set_color(c.name(QColor.HexRgb))
        self.slider.blockSignals(True)
        self.slider.setValue(round(c.alpha() * 100 / 255))
        self.slider.blockSignals(False)
        self.label.setText(f"{self.slider.value()}%")

    def value(self) -> str:
        c = QColor(self.btn.color)
        c.setAlpha(round(self.slider.value() * 255 / 100))
        return c.name(QColor.HexArgb)
