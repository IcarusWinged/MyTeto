"""Settings tab 1: provider, API key, custom URL, model."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QLabel, QLineEdit, QPushButton

from teto_core.providers import PROVIDERS
from ui.icons import IconLabel
from ui.settings.layout import hint, hrow, row


TITLE = "Model"


def build(dlg, g) -> None:
    """Fill grid `g` with this tab's rows; widgets are stored on `dlg` (the SettingsDialog)."""
    m = dlg.m
    dlg.provider = QComboBox()
    for pid, p in PROVIDERS.items():
        dlg.provider.addItem(p.name, pid)
    dlg.provider.setCurrentIndex(dlg.provider.findData(m.pid))
    dlg.provider.currentIndexChanged.connect(dlg._provider_changed)
    row(g, "Provider", dlg.provider)

    dlg.key = QLineEdit(echoMode=QLineEdit.Password)
    rm = QPushButton("Remove")
    rm.clicked.connect(dlg._remove_key)
    row(g, "API key", hrow(dlg.key, rm))
    dlg.key_state = QLabel(objectName="hint", textFormat=Qt.PlainText)
    hint(g, dlg.key_state)

    dlg.url = QLineEdit(m.custom_url)
    dlg.url_label = IconLabel("Custom URL")
    g.addWidget(dlg.url_label, g._r, 0)
    g.addWidget(dlg.url, g._r, 1)
    g._r += 1

    dlg.model = QComboBox(editable=True)
    dlg.model.setInsertPolicy(QComboBox.NoInsert)
    dlg.fetch = QPushButton("Fetch")
    dlg.fetch.clicked.connect(dlg._fetch)
    row(g, "Model", hrow(dlg.model, dlg.fetch))
    dlg.status = QLabel(objectName="hint", textFormat=Qt.PlainText)
    hint(g, dlg.status)
