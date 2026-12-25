"""Regression test for the chat window glitch-loop (opening / closing / resizing flickers or re-renders in a loop).

    python tools/chat_glitch_test.py                      (offscreen, as in CI)
    SHOT_DIR=shots MYTETO_NATIVE=1 python tools/chat_glitch_test.py   (real desktop: also saves screenshots)
"""
import os
import sys
import tempfile
from pathlib import Path

NATIVE = os.environ.get("MYTETO_NATIVE") == "1"
os.environ.update(PET_ASSISTANT_HOME=tempfile.mkdtemp())
if not NATIVE:
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from avatar import bootstrap  # noqa: E402

assert bootstrap.prepare(), "PySide6-WebEngine is not installed"

from PySide6.QtCore import QEvent, QEventLoop, QObject, QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from teto_core import storage  # noqa: E402

storage.save_settings(moogle_character="teto")
from ui.chat import window as chatmod  # noqa: E402
from ui.teto.widget import TetoWindow  # noqa: E402

qa = QApplication([])
fails = []
SHOTS = Path(os.environ["SHOT_DIR"]) if os.environ.get("SHOT_DIR") else None
if SHOTS:
    SHOTS.mkdir(parents=True, exist_ok=True)


def check(cond, label):
    print(("ok   " if cond else "FAIL ") + label)
    if not cond:
        fails.append(label)


def wait(ms):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


class Counter(QObject):
    KINDS = {QEvent.Show: "show", QEvent.Hide: "hide", QEvent.Resize: "resize", QEvent.StyleChange: "style",
             QEvent.FontChange: "font", QEvent.WindowActivate: "activate", QEvent.LayoutRequest: "layout",
             QEvent.Move: "move"}

    def __init__(self):
        super().__init__()
        self.n = {}

    def eventFilter(self, _o, e):
        k = self.KINDS.get(e.type())
        if k:
            self.n[k] = self.n.get(k, 0) + 1
        return False

    def reset(self):
        self.n = {}


calls = {"restyle": 0, "rebuild": 0, "raise": 0}
orig_restyle, orig_rebuild = chatmod.ChatWindow.restyle, chatmod.ChatWindow.rebuild
chatmod.ChatWindow.restyle = lambda self: (calls.__setitem__("restyle", calls["restyle"] + 1), orig_restyle(self))[1]
chatmod.ChatWindow.rebuild = lambda self: (calls.__setitem__("rebuild", calls["rebuild"] + 1), orig_rebuild(self))[1]

w = TetoWindow()
w.show()
wait(2500)
for i in range(6):
    w.messages.append(("You" if i % 2 == 0 else w.char_name,
                       f"Message number {i}: " + "lorem ipsum dolor sit amet " * (4 + i), i % 2 == 0))

w.open_chat()
win = w.chat_window
cnt = Counter()
win.installEventFilter(cnt)
wait(600)

# 1. open / close 30 times: at most ONE restyle per cycle is allowed, and nothing may re-render when nothing changed
calls.update(restyle=0, rebuild=0)
cnt.reset()
for _ in range(30):
    win.hide()
    wait(15)
    w.open_chat()
    wait(15)
check(calls["rebuild"] == 0, f"reopening an unchanged chat does not rebuild it (rebuilds={calls['rebuild']})")
check(calls["restyle"] <= 1, f"reopening an unchanged chat does not restyle it (restyles={calls['restyle']})")

# 2. nothing keeps happening once it is open and idle (a loop would keep firing events)
cnt.reset()
wait(1500)
busy = {k: v for k, v in cnt.n.items() if k != "move"}
check(sum(busy.values()) <= 2, f"idle open chat window is quiet {busy}")

# 3. asking to open it while it is already open must not re-render it
calls.update(restyle=0, rebuild=0)
for _ in range(10):
    w.open_chat()
wait(300)
check(calls["rebuild"] == 0 and calls["restyle"] == 0, f"open_chat() on an open window is a no-op (restyle={calls['restyle']} rebuild={calls['rebuild']})")

# 4. a real change (new message while hidden) is still picked up on reopen
win.hide()
w.messages.append((w.char_name, "A brand new reply", False))
w.open_chat()
wait(200)
texts = [m.text for m in win.box.findChildren(chatmod.Message)]
check("A brand new reply" in texts, "a message added while hidden shows after reopening")

# 5. resizing around the height where a scrollbar appears/disappears settles (no flip-flop)
bar = win.scroll.verticalScrollBar()
flips = 0
for h in range(470, 700, 3):
    win.resize(450, h)
    last = None
    for _ in range(6):
        wait(5)
        vis = bar.isVisible() and bar.maximum() > 0
        if last is not None and vis != last:
            flips += 1
        last = vis
check(flips <= 2, f"scrollbar does not flip-flop while resizing (flips={flips})")
cnt.reset()
wait(800)
check(sum(v for k, v in cnt.n.items() if k != "move") <= 2, f"quiet after resizing {cnt.n}")

# 6. collapse / expand / maximise / restore do not re-render the messages
calls.update(restyle=0, rebuild=0)
for _ in range(5):
    win.toggle_collapsed()
    wait(30)
    win.toggle_collapsed()
    wait(30)
    win.toggle_maximized()
    wait(60)
    win.toggle_maximized()
    wait(60)
check(calls["rebuild"] <= 10, f"collapse / maximise do not rebuild every time (rebuilds={calls['rebuild']} for 10 toggles)")
cnt.reset()
wait(800)
check(sum(v for k, v in cnt.n.items() if k != "move") <= 2, f"quiet after toggling {cnt.n}")

# 7. an app font change re-renders once, not in a loop
calls.update(restyle=0, rebuild=0)
f = qa.font()
f.setPointSize(f.pointSize() + 1)
qa.setFont(f)
wait(1200)
check(calls["restyle"] <= 3, f"font change restyles a bounded number of times (restyles={calls['restyle']})")
f.setPointSize(f.pointSize() - 1)
qa.setFont(f)
wait(600)

if SHOTS:
    win.move(40, 40)
    w.move(win.x() + win.width() + 20, 120)
    win.show()
    win.raise_()
    wait(800)
    win.grab().save(str(SHOTS / "chat_window.png"))
    if NATIVE:
        try:
            from PIL import ImageGrab
            ImageGrab.grab(all_screens=True).save(str(SHOTS / "desktop.png"))
        except Exception as exc:
            print("desktop grab failed:", exc)
            qa.primaryScreen().grabWindow(0).save(str(SHOTS / "desktop.png"))
    print("screenshots:", sorted(p.name for p in SHOTS.iterdir()))

print("\nALL OK" if not fails else "\nFAILED: " + "; ".join(fails))
sys.exit(1 if fails else 0)
