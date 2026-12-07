"""Recording mode: opaque window with a taskbar button (no Qt.Tool), still shows the avatar.  python tools/record_test.py"""
import os, sys, tempfile
from pathlib import Path
os.environ.update(QT_QPA_PLATFORM="offscreen", PET_ASSISTANT_HOME=tempfile.mkdtemp(), MYTETO_RECORD="1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from avatar import bootstrap
assert bootstrap.prepare()
from PySide6.QtCore import QEventLoop, QTimer, Qt
from PySide6.QtWidgets import QApplication
from teto_core import storage
storage._keyring = lambda: None
from ui.teto.widget import TetoWindow
qa = QApplication([]); w = TetoWindow(); w.show()
loop = QEventLoop(); QTimer.singleShot(1500, loop.quit); loop.exec()
bad = []
if (w.windowFlags() & Qt.WindowType_Mask) == Qt.Tool: bad.append("still a Tool window (no taskbar button)")
if w.testAttribute(Qt.WA_TranslucentBackground): bad.append("window is still translucent")
if not hasattr(w.sprite, "avatar"): bad.append("no avatar view")
print("FAIL " + "; ".join(bad) if bad else "ok   recording mode: opaque, taskbar button, avatar view present")
w.close(); sys.exit(1 if bad else 0)
