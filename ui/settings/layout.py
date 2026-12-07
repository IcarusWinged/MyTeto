"""Row helpers shared by the Settings tabs (a tab is a QGridLayout with an icon label in column 0)."""
from __future__ import annotations

from PySide6.QtWidgets import QHBoxLayout, QWidget

from ui.icons import IconLabel


def row(g, label, widget, span=False):
    if label:
        g.addWidget(IconLabel(label), g._r, 0)
    if isinstance(widget, QWidget):
        g.addWidget(widget, g._r, 1)
    else:
        g.addLayout(widget, g._r, 1)
    g._r += 1


def hint(g, label):
    g.addWidget(label, g._r, 1)
    g._r += 1


def hrow(*widgets):
    h = QHBoxLayout()
    h.setSpacing(6)
    for i, w in enumerate(widgets):
        h.addWidget(w, 1 if i == 0 else 0)
    return h
