"""Stress the whole Teto widget (Qt offscreen):  python tools/stress_widget.py

Long streamed answers with split emotion tags, rapid animations, quality switching, key pasting.
Fails on any uncaught exception, a giant avatar, or large memory growth (when psutil is installed)."""
import os
import random
import sys
import tempfile
import traceback
from pathlib import Path

os.environ.update(QT_QPA_PLATFORM="offscreen", PET_ASSISTANT_HOME=tempfile.mkdtemp())
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from avatar import bootstrap  # noqa: E402

assert bootstrap.prepare(), "PySide6-WebEngine is not installed"

from PySide6.QtCore import QEventLoop, QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from teto_core import storage  # noqa: E402

storage._keyring = lambda: None
storage.save_settings(moogle_character="teto", moogle_avatar_quality="low")
from ui.teto.widget import TetoWindow  # noqa: E402

errors = []
sys.excepthook = lambda *a: errors.append("".join(traceback.format_exception(*a)))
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


def rss_mb():
    try:
        import psutil
        return psutil.Process().memory_info().rss / 1e6
    except ImportError:
        return None


w = TetoWindow()
w.show()
screen_h = qa.primaryScreen().availableGeometry().height()
check(w.sprite.height() <= 0.42 * screen_h + 1, f"avatar is small: {w.sprite.width()}x{w.sprite.height()} on a {screen_h}px-high screen")
check(w.avatar_quality == "low", "saved quality 'low' applied")
wait(90_000, lambda: w.sprite.avatar.is_ready)
check(w.sprite.avatar.is_ready, "avatar ready")
wait(8000)                                                      # let software WebGL finish allocating before the baseline
rss0 = rss_mb()

WORDS = "kasane teto bread baguette hello great sorry wow what how why code yes no thanks kupo".split()
TAGS = ["[joy] ", "[fun] ", "[angry] ", "[sorrow] ", "[surprised] ", "[neutral] ", "[giggle] ", ""]
for convo in range(6):                                           # six long streamed answers
    w.reply, w.raw_reply, w.emotion_seen, w._derived_reply = "", "", None, ""
    text = random.choice(TAGS) + " ".join(random.choice(WORDS) for _ in range(300))
    i = 0
    while i < len(text):
        step = random.randint(1, 7)                              # tags are routinely split across chunks
        w._on_chunk(text[i:i + step])
        i += step
        if i % 40 < step:
            qa.processEvents()
    w._on_done()
    check("[" not in w.reply[:12] or w.reply.startswith("[giggle"), f"answer {convo + 1} shows no leftover tag")

for _ in range(300):                                             # rapid animations
    w.play(random.choice(list(w.sheet.anims)))
    if _ % 30 == 0:
        qa.processEvents()
for mode in ("auto", "high", "medium", "low", "bogus") * 6:      # quality switching
    w.set_avatar_quality(mode, remember=False)
    qa.processEvents()
wait(60_000, lambda: w.sprite.avatar.is_ready)
check(w.sprite.avatar.is_ready and w.sprite.height() <= 0.42 * screen_h + 1, "still alive and small after stress")

w._store_key("sk-or-v1-" + "a" * 40)                             # paste-key path
check(storage.get_key(__import__("teto_core.providers", fromlist=["PROVIDERS"]).PROVIDERS["openrouter"]) is not None, "pasted key saved")
w._store_key("has spaces")                                       # junk must not crash
wait(4000)

rss_mid = rss_mb()
print(f"rss before watchdog reloads: {rss_mid - rss0:.0f} MB growth")
# bubble text reduction + voice settings under stress: any font size / theme / text length always fits, never crashes
import random  # noqa: E402
rnd = random.Random(7)
words = "bread drills baguette Teto sing hello friend because honestly absolutely incredible supercalifragilisticexpialidocious".split()
bad = 0
for i in range(150):
    th = rnd.choice(("light", "dark")); px = rnd.choice((9, 10, 12, 14, 16, 18, 20))
    w.set_theme(th); w.style["font"] = px; w.styles[th]["font"] = px; w.apply_style()
    if rnd.random() < 0.2:
        w.toggle_expanded()
    w.say(" ".join(rnd.choice(words) for _ in range(rnd.randint(1, 90))), 0)
    if w.bubble.heightForWidth(w.bubble.width()) > w.bubble_area.height():
        bad += 1
    w.speaker.set_pitch(rnd.uniform(-3, 3)); w.speaker.set_voice(rnd.choice(("", "Zira", "nope")))
    if i % 25 == 0:
        wait(30)
check(bad == 0, f"bubble text always fits its box over 150 random font/theme/length combos ({bad} overflowed)")
_n = []
for px in (10, 14, 18):
    w.style["font"] = px; w.styles[w.theme]["font"] = px; w.apply_style()
    w.say("word " * 200, 0); _n.append(len(w.bubble.text()))
check(_n[0] > _n[1] > _n[2], f"bigger font -> less text shown ({_n})")
w.speaker.set_pitch(0.25)

# watchdog: a stuck / crashed page is reloaded and comes back ready
av = w.sprite.avatar
check(av.reload_avatar("stress test") and av.restarts == 1, "watchdog reload accepted")
wait(90_000, lambda: av.is_ready)
WIN_CI = os.name == "nt"   # the Windows runner's software GL cannot make a 2nd WebGL context in one process; the app then falls back to the still picture
if WIN_CI and not av.is_ready:
    print("note  Windows CI: no 2nd WebGL context after reload (expected; Teto falls back to the thumbnail)")
else:
    check(av.is_ready, "avatar is ready again after a watchdog reload")
calls = []
real_reload = av.reload_avatar
av.reload_avatar = lambda why="": calls.append(why) or True      # only check that the watchdog decides to reload
av._pending = 99                                                 # simulate a page that stopped answering
av.is_ready = True
av._check_health()
av.reload_avatar = real_reload
check(len(calls) == 1 and "stopped answering" in calls[0], "unanswered health checks trigger a reload")
wait(8000)
rss_after_reloads = rss_mb()
print(f"rss after 2 watchdog reloads: +{rss_after_reloads - rss_mid:.0f} MB (software WebGL keeps old textures a while)")

# no cache build-up on disk; clearing works
from teto_core import cache  # noqa: E402
check(cache.usage() < 1_000_000, f"disk cache stays tiny ({cache.usage()} bytes)")
(cache.cache_dir() / "junk").write_bytes(b"x" * 5000)
w.contextMenuEvent  # menu entry exists; the action itself is cache.clear
cache.clear()
check(cache.usage() == 0, "cache.clear() empties it")

if rss0 and rss_mid:
    check(rss_mid - rss0 < 700, f"memory growth {rss_mid - rss0:.0f} MB < 700 MB (main process, before reloads)")
    check(rss_after_reloads - rss_mid < 700, f"2 watchdog reloads cost {rss_after_reloads - rss_mid:.0f} MB < 700 MB")
check(not errors, "no uncaught exceptions" + (f": {errors[0][-400:]}" if errors else ""))
w.close()
# ---- v_2.1: streaming latency + chat box toggle under stress
import time as _t  # noqa: E402
_words = ("bread drills baguette " * 40).split()
_t0 = _t.perf_counter()
for i in range(1, len(_words) + 1):
    w._on_chunk(_words[i - 1] + " ")
    qa.processEvents()
_per = (_t.perf_counter() - _t0) / len(_words) * 1000
check(_per < 25, f"streaming chunk handling {_per:.1f} ms per word (< 25 ms)")
for i in range(30):
    w.set_chat_box(i % 2 == 0, remember=False); w.set_bubble(i % 3 == 0, remember=False)
w.set_chat_box(True, remember=False); w.set_bubble(True, remember=False)
check(not w.mini_input.isHidden() and w.chat_box_on, "chat box toggled 30x ends visible")

sys.exit(1 if fails else 0)
