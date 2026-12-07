"""Phase 0 spike: show the Teto avatar in a transparent always-on-top window.

    python tools/avatar_spike.py [--debug] [model.vrm]

Keys:  1 joy  2 fun  3 angry  4 sorrow  5 surprised  0 neutral   Space talk on/off   G cycle gesture   Esc quit
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from avatar import chromium  # noqa: E402  (must precede QApplication)

chromium.apply()

from PySide6.QtCore import Qt, QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget  # noqa: E402

from avatar import config  # noqa: E402
from avatar.lipsync import strength_of, vowel_of  # noqa: E402
from avatar.view import AvatarView  # noqa: E402

EMOTIONS = {Qt.Key.Key_1: "joy", Qt.Key.Key_2: "fun", Qt.Key.Key_3: "angry", Qt.Key.Key_4: "sorrow",
            Qt.Key.Key_5: "surprised", Qt.Key.Key_0: "neutral"}
GESTURES = ("nod", "shake", "tilt", "bounce", "think")


class SpikeWindow(QWidget):
    def __init__(self, model, debug):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.avatar = AvatarView(model, self, debug=debug)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.avatar)
        self.resize(*config.DEFAULT_SIZE)
        self.talking, self.g = False, 0
        self.demo = QTimer(self)
        self.demo.setInterval(180)
        self.demo.timeout.connect(self._fake_chunk)
        self.avatar.ready.connect(self._on_ready)
        self.avatar.failed.connect(lambda m: print("avatar error:", m))
        self.avatar.load_avatar()
        self.avatar.enable_window_drag(self)

    def _on_ready(self):
        print("ready;", config.CREDIT)
        self.avatar.follow_cursor(True)
        self.avatar.request_info(lambda info: print("info:", info))

    def _fake_chunk(self):  # stands in for streamed LLM chunks
        word = ("ka", "su", "ne", "te", "to", "bread", "kupo")[self.g % 7]
        self.g += 1
        self.avatar.pulse_mouth(vowel_of(word) or "a", strength_of(word))

    def keyPressEvent(self, ev):
        k = ev.key()
        if k == Qt.Key.Key_Escape:
            QApplication.quit()
        elif k in EMOTIONS:
            self.avatar.set_emotion(EMOTIONS[k])
        elif k == Qt.Key.Key_Space:
            self.talking = not self.talking
            self.avatar.set_talking(self.talking)
            self.demo.start() if self.talking else self.demo.stop()
        elif k == Qt.Key.Key_G:
            self.g += 1
            self.avatar.gesture(GESTURES[self.g % len(GESTURES)])

    def closeEvent(self, ev):
        self.avatar.close()
        super().closeEvent(ev)


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    app = QApplication(sys.argv)
    w = SpikeWindow(config.find_model(args[0] if args else None), "--debug" in sys.argv)
    w.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
