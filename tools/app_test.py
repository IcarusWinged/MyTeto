"""Teto app test (Qt offscreen): fake API server + widget; chat, code routing, saving, chat window, layout.

    python tools/app_test.py      (needs PySide6-WebEngine; in a root/CI container set
                                   QTWEBENGINE_CHROMIUM_FLAGS="--no-sandbox --use-angle=swiftshader --enable-unsafe-swiftshader")"""
import os, sys, threading, tempfile
from pathlib import Path
os.environ.update(QT_QPA_PLATFORM="offscreen", PET_ASSISTANT_HOME=tempfile.mkdtemp(), CUSTOM_API_KEY="local")
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from avatar import bootstrap
assert bootstrap.prepare(), "PySide6-WebEngine is not installed"
from http.server import ThreadingHTTPServer
import fake_server
srv = ThreadingHTTPServer(("127.0.0.1", 8765), fake_server.H)
threading.Thread(target=srv.serve_forever, daemon=True).start()

from PySide6.QtCore import QEventLoop, QTimer, Qt
from PySide6.QtGui import QColor, QPainter, QPixmap
from PySide6.QtWidgets import QApplication
from teto_core import storage
storage._keyring = lambda: None
storage.save_settings(moogle_provider="custom", moogle_custom_url="http://127.0.0.1:8765/v1",
                      moogle_models={"custom": "fake-mini"})
from ui.teto.widget import TetoWindow
from ui.settings.dialog import SettingsDialog
qa = QApplication([])
w = TetoWindow(); w.show()

def wait(ms):
    loop = QEventLoop(); QTimer.singleShot(ms, loop.quit); loop.exec()

wait(300)
w.mini_input.setText("hello there"); w.mini_input.returnPressed.emit()
g0 = w.pos()
assert w.mini_input.text() == ""
wait(1800)
assert w.history and w.history[-1]["role"] == "assistant", w.history
print("reply:", w.bubble.text())
assert w.pos() == g0, (w.pos(), g0)  # window must not move per reply
w.toggle_expanded(); wait(200)
w.mini_input.setText("what is 2+2?"); w.mini_input.returnPressed.emit()
wait(1800)
print("expanded reply:", w.history[-1]["content"])
w.toggle_expanded(); wait(100)
w.mini_input.setText("sk-or-v1-" + "a" * 40)
assert w.submit(w.mini_input.text()) is True and len(w.history) == 4  # key never sent

# settings dialog: recolor + apply
d = SettingsDialog(w); d.show(); wait(200)
d.glow.set_value("#b36e9bff"); d.bubble_bg.set_value("#e6ffd9f2"); d.bubble_fg.set_color("#4a1a5c")
d.input_bg.set_value("#cc2a2040"); d.input_fg.set_color("#ffffff"); d.font.setValue(12)
d.model.setCurrentText("fake-large"); d.apply(); wait(200)
assert w.models["custom"] == "fake-large" and storage.load_settings()["moogle_styles"][w.theme]["bubble_fg"] == "#4a1a5c"
d.close()
w.mini_input.setText("styled?"); w.mini_input.returnPressed.emit(); wait(1800)
from ui.fonts import apply_app_font
from PySide6.QtGui import QFontDatabase
# ---- chat.txt, clear chat, watchdog, stop-then-send, key cache
import time as _t
w.transcript.clear(); w.history.clear()
w.mini_input.setText("save me"); w.mini_input.returnPressed.emit(); wait(1500)
assert len(w.transcript) == 2, w.transcript
w.save_chat(); txt = w.chat_file.read_text(encoding="utf-8"); assert "save me" in txt and "===" in txt, txt
assert os.name == "nt" or (w.chat_file.stat().st_mode & 0o077) == 0      # private file (POSIX permission bits do not exist on Windows)
w.new_chat(); assert not w.history and not w.transcript and w.mini_input.text() == ""
w.save_chat(clear=True)                                  # nothing to save: no crash
w._set_autosave(True); w.mini_input.setText("auto"); w.mini_input.returnPressed.emit(); wait(1500)
assert "auto" in w.chat_file.read_text(encoding="utf-8"); w._set_autosave(False)
# stop, then send again straight away: must not say "busy"
w.mini_input.setText("first"); w.mini_input.returnPressed.emit(); w.stop_reply(); assert w.worker is None
assert w.submit("second") is True; wait(1500); assert w.worker is None
# watchdog: a worker that never answers is dropped with a message
class Hang:
    def stop(self): pass
w.worker = Hang(); w._timed_out(); assert w.worker is None and "took too long" in w.bubble.text()
assert w._key() == w._key() and w.pid in w._key_cache

# ---- chat box: named messages, code routing, tiny bubble never shows code
from ui.chat.render import to_html, wants_code, strip_markdown
assert wants_code("write a python script") and not wants_code("how are you today")
w.new_chat()
w.mini_input.setText("hello there"); w.mini_input.returnPressed.emit(); wait(1500)
assert w.chat_mode is False and "```" not in w.bubble.text()
w.mini_input.setText("write a python function"); w.mini_input.returnPressed.emit(); wait(100)
assert w.chat_mode is True and w.bubble.text() == w.ch.lines["coding"], w.bubble.text()
wait(1500)
w.worker = None; w.reply = "Sure:\n```python\nprint(1)\n```"; w.chat_mode = False
w._on_chunk(""); assert "print" not in w.bubble.text() and w.chat_mode is True
w._on_done(); assert w.bubble.text() == w.ch.lines["code"] and w.code_pending
w.open_chat(); win = w.chat_window; assert win.isVisible() and len(w.messages) >= 3
names = {n for n, _, _ in w.messages}; assert w.name in names and w.char_name in names, names
html_ = to_html("<script>x</script>\n```python\nx = '<i>'\n```", {"fg": "#000", "muted": "#444", "style": "friendly", "code_bg": "#eee", "inline_bg": "#ddd"})
assert "<script>" not in html_ and "<i>" not in html_ and "span" in html_
w.bubble.clicked.emit(); assert win.isVisible()
w.new_chat(); assert not w.messages; win.hide()
# ---- Teto never says kupo
assert w._no_kupo("Kupo! Sure, kupo. Done kupo!") == "Sure, Done "
assert "kupo" not in "".join(w.ch.lines.values()).lower()
print("OK")

# ---- chat box: clear really empties it; messages re-wrap and are never cropped when resized or the font grows
w.new_chat(); w.mini_input.setText("write a python function"); w.mini_input.returnPressed.emit(); wait(1500)
w.open_chat(); win = w.chat_window; wait(200)
from ui.chat.window import Message
assert len(win.box.findChildren(Message)) >= 2
w.new_chat(); wait(100)
assert not [m for m in win.box.findChildren(Message) if m.isVisible()], "clear left messages on screen"
w.style["font"] = 16; win.restyle(); w.mini_input.setText("hi"); w.mini_input.returnPressed.emit(); wait(1500)
for width in (340, 700, 400):
    win.resize(width, 580); wait(200)
    for m in win.box.findChildren(Message):
        doc = m.body.document(); assert m.body.height() >= int(doc.size().height()), (width, m.body.height(), doc.size().height())
        assert abs(doc.textWidth() - m.body.width()) <= 2, (doc.textWidth(), m.body.width())
print("CHAT OK")

# ---- non-code answers are capped at 2 short sentences; corner buttons are tiny and sit at the window's right edge
from ui.chat.render import shorten
long_ = "Thank you so much, CLoud! It looks like you are complimenting my work. That makes my spring wiggle with joy! If you need more, just ask. What next?"
s = shorten(long_); assert s.count(".") + s.count("!") <= 2 and len(s.split()) <= 30, s
w.code_question = False; assert w._finish_text(long_) == s
w.code_question = True; assert w._finish_text(long_) == long_
w.code_question = False
w.expanded = False; w.toggle_expanded(); wait(100)
for b, _ in w.corner_buttons:
    assert b.isVisible() and b.width() <= 22 and b.x() + b.width() <= w.width(), (b.geometry(), w.width())
assert max(b.x() for b, _ in w.corner_buttons) >= w.width() - 30
w.toggle_expanded()
print("UI OK")

# ---- chat window: full screen, restore, collapse
win = w.chat_window; win.show(); wait(100)
g0 = win.geometry()
win.toggle_maximized(); wait(150)
scr = win.screen().availableGeometry(); assert win._maxed and win.width() == scr.width() and win.height() == scr.height(), (win.geometry(), scr)
win.toggle_maximized(); wait(150); assert not win._maxed and win.geometry().size() == g0.size(), (win.geometry(), g0)
h = win.height(); win.toggle_collapsed(); wait(100); assert win._collapsed and win.height() < 120 and not win.input.isVisible(), win.height()
win.toggle_collapsed(); wait(100); assert not win._collapsed and win.input.isVisible() and abs(win.height() - h) <= 2, (win.height(), h)
print("WINDOW OK")

# ---- toggling the answer box must not shift Teto sideways
w.move(300, 250); w.expanded = False; w._apply_layout_mode(); wait(50)
c0, b0 = w.sprite.mapToGlobal(w.sprite.rect().center()), w.geometry().bottom()
for _ in range(3):
    w.toggle_expanded(); wait(80)
    c = w.sprite.mapToGlobal(w.sprite.rect().center())
    assert abs(c.x() - c0.x()) <= 1 and w.geometry().bottom() == b0, (c, c0, w.geometry().bottom(), b0)
print("WINDOW STAYS PUT OK")

# ---- the avatar page actually started, and the window is small
av = getattr(w.sprite, "avatar", None)
assert av is not None, "no 3D avatar view"
assert w.sprite.height() <= 0.42 * qa.primaryScreen().availableGeometry().height() + 1, w.sprite.size()
w.close()
print("ALL OK")
