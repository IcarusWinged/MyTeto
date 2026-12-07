"""Settings tab 4: chat box and chat.txt."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QLabel, QPushButton

from ui.settings.layout import hint, row


TITLE = "Chat"


def build(dlg, g) -> None:
    """Fill grid `g` with this tab's rows; widgets are stored on `dlg` (the SettingsDialog)."""
    m = dlg.m
    open_btn = QPushButton("Open chat box", objectName="primary", cursor=Qt.PointingHandCursor)
    open_btn.clicked.connect(lambda _=False: (dlg.apply(), m.open_chat()))
    row(g, "Chat box", open_btn)
    dlg.autosave = QComboBox()
    dlg.autosave.addItem("Off", False)
    dlg.autosave.addItem("Every answer", True)
    dlg.autosave.setCurrentIndex(dlg.autosave.findData(m.autosave_chat))
    row(g, "Save to chat.txt", dlg.autosave)
    dlg.tts = QComboBox()
    dlg.tts.addItem("Off (silent)", False)
    dlg.tts.addItem("On (system voice)", True)
    dlg.tts.setCurrentIndex(dlg.tts.findData(bool(m.speaker.enabled)))
    dlg.tts.setEnabled(m.speaker.available)
    row(g, "Read answers aloud", dlg.tts)
    dlg.voice = QComboBox()
    dlg.voice.addItem("Auto (Zira, else a female voice)", "")
    for name, gender in m.speaker.voices():
        dlg.voice.addItem(f"{name} ({gender.lower()})", name)
    dlg.voice.setCurrentIndex(max(0, dlg.voice.findData(m.speaker.voice_name)))
    dlg.voice.setEnabled(m.speaker.available)
    row(g, "Voice", dlg.voice)
    dlg.pitch = QComboBox()
    for label, val in (("Lower", -0.3), ("Normal", 0.0), ("Bright (default)", 0.25), ("Higher", 0.5), ("Very high", 0.8)):
        dlg.pitch.addItem(label, val)
    dlg.pitch.setCurrentIndex(max(0, min(range(dlg.pitch.count()), key=lambda i: abs(dlg.pitch.itemData(i) - m.speaker.pitch))))
    dlg.pitch.setEnabled(m.speaker.available)
    row(g, "Voice pitch", dlg.pitch)
    test = QPushButton("Test voice", cursor=Qt.PointingHandCursor)
    test.clicked.connect(lambda _=False: (m.speaker.set_voice(dlg.voice.currentData()), m.speaker.set_pitch(dlg.pitch.currentData()), m.speaker.say_now("Hi, I'm Teto! Got any bread?")))
    row(g, "", test)
    if not m.speaker.available:
        hint(g, QLabel("No system voice found. Windows has one built in; on Linux install speech-dispatcher.",
                       objectName="hint", wordWrap=True, textFormat=Qt.PlainText))
    for label, fn in (("Save chat now", lambda: m.save_chat()), ("Clear chat", lambda: m.new_chat()),
                      ("Open chat.txt", lambda: m.open_chat_file())):
        b = QPushButton(label, cursor=Qt.PointingHandCursor)
        b.clicked.connect(lambda _=False, fn=fn: fn())
        row(g, "", b)
    hint(g, QLabel("Code answers always open in the chat box; the tiny bubble just tells you when they are ready.",
                   objectName="hint", wordWrap=True, textFormat=Qt.PlainText))
