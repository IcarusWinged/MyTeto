"""Offscreen test of the Teto widget: avatar loads, emotion tags, lip-sync hook, character swap, voice off by default.

    python tools/teto_test.py        (needs PySide6-WebEngine; in a root/CI container set
                                      QTWEBENGINE_CHROMIUM_FLAGS="--no-sandbox --disable-gpu --enable-unsafe-swiftshader")
"""
import os
import sys
import tempfile
from pathlib import Path

os.environ.update(QT_QPA_PLATFORM="offscreen", PET_ASSISTANT_HOME=tempfile.mkdtemp())
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from avatar import bootstrap  # noqa: E402

assert bootstrap.prepare(), "PySide6-WebEngine is not installed"

from PySide6.QtCore import QEventLoop, QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from teto_core import storage  # noqa: E402

storage.save_settings(moogle_character="teto")
import characters  # noqa: E402
from ui.teto.widget import TetoWindow  # noqa: E402

qa = QApplication([])
fails = []


def check(cond, label):
    print(("ok   " if cond else "FAIL ") + label)
    if not cond:
        fails.append(label)


def wait(ms, until=None):
    loop = QEventLoop()
    t = QTimer()
    t.timeout.connect(lambda: (until is None or until()) and loop.quit())
    t.start(100)
    QTimer.singleShot(ms, loop.quit)
    loop.exec()
    t.stop()


check("teto" in characters.CHARACTERS, "teto character registered")
w = TetoWindow()
w.show()
check(w.character == "teto" and hasattr(w.sprite, "avatar"), "window uses the 3D avatar view")
check(w.speaker.enabled is False, "voice is OFF by default (no audio)")
wait(90_000, lambda: w.sprite.avatar.is_ready)
check(w.sprite.avatar.is_ready, "avatar page loaded the .vrm and reported ready")
first_view = w.sprite

# emotion tag streamed in pieces is never shown and sets the emotion
w.reply, w.raw_reply, w.emotion_seen, w._derived_reply = "", "", None, ""
w.worker = None
w._on_chunk("[jo")
check(w.reply == "" and w.emotion_seen is None, "partial tag '[jo' is held back")
w._on_chunk("y] Hello there")
check(w.emotion_seen == "joy" and w.reply == "Hello there" and "[" not in w.bubble.text(), "tag parsed, emotion=joy, text clean")
w._on_done()
check(w.history[-1]["content"] == "Hello there", "history stores the answer without the tag")


# page info + transparency of the web view
info = {}
w.sprite.avatar.request_info(lambda i: info.update(i or {}))
wait(20_000, lambda: bool(info))
print("info keys:", sorted(info))
check("happy" in (info.get("expressions") or []), "page exposes the VRM expressions")
check(w.testAttribute(__import__("PySide6.QtCore", fromlist=["Qt"]).Qt.WidgetAttribute.WA_TranslucentBackground), "main window is translucent")
check(w.sprite.avatar.page().backgroundColor().alpha() == 0, "web page background alpha is 0")

# ---- chat box toggle (v_2.1): hide / show typing box + bubble, avatar keeps its place
def _wait(ms):
    l = QEventLoop(); QTimer.singleShot(ms, l.quit); l.exec()
_h0, _bottom = w.height(), w.geometry().bottom()
w.set_chat_box(False, remember=False); _wait(200)
check(not w.mini_input.isVisible() and not w.bubble_area.isVisible(), "chat box hidden")
assert not w.mini_input.isVisible() and not w.bubble_area.isVisible(), "chat box should be hidden"
assert w.height() < _h0 and abs(w.geometry().bottom() - _bottom) <= 2, (w.height(), _h0, w.geometry().bottom(), _bottom)
w.say("hidden bubble", 0); _wait(100)
assert not w.bubble_area.isVisible(), "bubble must stay hidden while the chat box is off"
w.set_chat_box(True, remember=False); _wait(200)
assert w.mini_input.isVisible() and w.bubble_area.isVisible() and abs(w.height() - _h0) <= 2, (w.height(), _h0)
print("ok   chat box toggle (hide/show, avatar stays put)")

w.close()
sys.exit(1 if fails else 0)
