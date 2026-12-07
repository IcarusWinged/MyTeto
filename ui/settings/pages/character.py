"""Settings tab 3: your name, size, 3D avatar quality."""
from __future__ import annotations

from PySide6.QtWidgets import QComboBox, QLineEdit

from avatar import quality as avatar_quality
from ui.settings.layout import row


TITLE = "Character"


def build(dlg, g) -> None:
    """Fill grid `g` with this tab's rows; widgets are stored on `dlg` (the SettingsDialog)."""
    m = dlg.m
    dlg.name = QLineEdit(m.name)
    row(g, "Your name", dlg.name)
    dlg.size = QComboBox()
    for sc in (2, 3, 4, 5):
        dlg.size.addItem(f"{sc}x", sc)
    dlg.size.setCurrentIndex(dlg.size.findData(m.scale))
    row(g, "Size", dlg.size)
    dlg.avatar_quality = QComboBox()
    for mode, label in avatar_quality.LABELS.items():
        dlg.avatar_quality.addItem(label, mode)
    dlg.avatar_quality.setCurrentIndex(dlg.avatar_quality.findData(m.avatar_quality))
    row(g, "3D avatar quality", dlg.avatar_quality)
