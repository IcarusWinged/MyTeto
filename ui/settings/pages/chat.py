"""Settings tab 4: chat box and chat.txt."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QPushButton, QSlider, QWidget

from services.tts import PITCH_STEPS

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
    dlg.pitch = QSlider(Qt.Horizontal)
    dlg.pitch.setRange(-30, 100)                      # percent of the engine's range; 100 = the highest pitch it allows
    dlg.pitch.setValue(round(m.speaker.pitch * 100))
    dlg.pitch.setTickPosition(QSlider.TicksBelow)
    dlg.pitch.setTickInterval(10)
    dlg.pitch.setSingleStep(5)
    dlg.pitch.setPageStep(10)
    dlg.pitch.setEnabled(m.speaker.available)
    dlg.pitch_val = QLabel(objectName="hint")
    def _pitch_text(v):
        name = min(PITCH_STEPS, key=lambda s: abs(s[0] * 100 - v))[1]
        dlg.pitch_val.setText(f"{v / 100:+.2f}  ({name})")
    dlg.pitch.valueChanged.connect(_pitch_text)
    dlg.pitch.sliderReleased.connect(lambda: (m.speaker.set_pitch(dlg.pitch.value() / 100), m.speaker.say_now("This is my voice at this pitch!")))   # hear it when you let go
    _pitch_text(dlg.pitch.value())
    row(g, "Voice pitch", dlg.pitch)
    row(g, "", dlg.pitch_val)
    presets = QHBoxLayout()
    for val, label in PITCH_STEPS:
        b = QPushButton(label.split(" (")[0], cursor=Qt.PointingHandCursor)
        b.clicked.connect(lambda _=False, v=val: dlg.pitch.setValue(round(v * 100)))
        presets.addWidget(b)
    pw = QWidget(); pw.setLayout(presets); presets.setContentsMargins(0, 0, 0, 0)
    row(g, "", pw)
    test = QPushButton("Test voice", cursor=Qt.PointingHandCursor)
    test.clicked.connect(lambda _=False: (m.speaker.set_voice(dlg.voice.currentData()), m.speaker.set_pitch(dlg.pitch.value() / 100), m.speaker.say_now("Hi, I'm Teto! Got any bread?")))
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
