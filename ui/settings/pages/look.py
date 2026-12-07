"""Settings tab 2: theme, colours, glow, font and text size."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QPushButton, QSlider

from ui.color_widgets import ColorButton, ColorOpacity
from ui.fonts import PIXEL_FONTS, SYSTEM_FONT, apply_app_font
from ui.settings.layout import hint, hrow, row


TITLE = "Look"


def build(dlg, g) -> None:
    """Fill grid `g` with this tab's rows; widgets are stored on `dlg` (the SettingsDialog)."""
    m = dlg.m
    st = m.style
    seg = QHBoxLayout()
    seg.setSpacing(0)
    dlg.light_btn, dlg.dark_btn = QPushButton("☀  Light", objectName="seg"), QPushButton("☾  Dark", objectName="seg")
    for b, name in ((dlg.light_btn, "light"), (dlg.dark_btn, "dark")):
        b.setCheckable(True)
        b.setCursor(Qt.PointingHandCursor)
        b.clicked.connect(lambda _=False, n=name: dlg.m.set_theme(n))
        seg.addWidget(b)
    seg.addStretch()
    row(g, "Mode", seg)

    dlg.bubble_bg = ColorOpacity(st["bubble_bg"])
    dlg.bubble_fg = ColorButton(st["bubble_fg"])
    dlg.input_bg = ColorOpacity(st["input_bg"])
    dlg.input_fg = ColorButton(st["input_fg"])
    dlg.glow = ColorOpacity(st["glow"])
    for label, w in (("Answer box", dlg.bubble_bg), ("Answer text", dlg.bubble_fg),
                     ("Typing box", dlg.input_bg), ("Typing text", dlg.input_fg),
                     ("Glow", dlg.glow)):
        if isinstance(w, ColorButton):
            h = QHBoxLayout()
            h.addWidget(w)
            h.addStretch()
            row(g, label, h)
        else:
            row(g, label, w)
    dlg.family = QComboBox()
    for fam in (*PIXEL_FONTS, SYSTEM_FONT):
        dlg.family.addItem(fam, fam)
    dlg.family.setCurrentIndex(max(0, dlg.family.findData(m.font_family)))
    dlg.family.currentIndexChanged.connect(lambda _=0: apply_app_font(dlg.family.currentData()))   # live preview
    row(g, "Font", dlg.family)
    dlg.font = QSlider(Qt.Horizontal, minimum=8, maximum=20, value=int(st["font"]))
    dlg.font_val = QLabel(f"{dlg.font.value()} px")
    dlg.font.valueChanged.connect(lambda v: dlg.font_val.setText(f"{v} px"))
    row(g, "Text size", hrow(dlg.font, dlg.font_val))
    hint(g, QLabel("Sliders set opacity: answer box, typing box and glow strength (0% hides the glow).",
                   objectName="hint", wordWrap=True, textFormat=Qt.PlainText))
    for w in (dlg.bubble_bg, dlg.bubble_fg, dlg.input_bg, dlg.input_fg, dlg.glow):
        w.changed.connect(dlg._preview)        # live preview while you pick
    dlg.font.valueChanged.connect(lambda _=0: dlg._preview())
