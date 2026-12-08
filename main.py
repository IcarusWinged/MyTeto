"""Entry point:  python main.py"""
from __future__ import annotations

import sys

if sys.version_info < (3, 13):  # the app targets Python 3.13+
    sys.exit(f"MyTeto needs Python 3.13 or newer (found {sys.version.split()[0]}).")

import os
import traceback

if "--set-key" in sys.argv or "--clear-key" in sys.argv:        # no window: just store / remove an API key
    from teto_core import keys

    sys.exit(keys.cli(sys.argv))
if "--version" in sys.argv:
    from version import VERSION

    sys.exit(print(f"MyTeto {VERSION}"))
if "--clear-cache" in sys.argv or "--cache-info" in sys.argv:    # no window: inspect / empty the cache folder
    from teto_core import cache

    sys.exit(cache.cli(sys.argv))
if "--record" in sys.argv:                                     # python main.py --record   (opaque, recorder-friendly)
    os.environ["MYTETO_RECORD"] = "1"
if "--quality" in sys.argv:                                    # python main.py --quality low   (auto | high | medium | low)
    i = sys.argv.index("--quality")
    os.environ["MYTETO_QUALITY"] = sys.argv[i + 1] if len(sys.argv) > i + 1 else "auto"

from avatar import bootstrap

if not bootstrap.prepare():   # QtWebEngine must be imported and configured before QApplication exists
    sys.exit("MyTeto needs the web engine that draws the 3D avatar:  pip install -r requirements.txt  (PySide6-WebEngine)")

from PySide6.QtCore import QPoint
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from teto_core import cache
from services.workers import warm_up
from ui.teto.widget import TetoWindow
from version import VERSION


def main() -> int:
    sys.excepthook = lambda *a: traceback.print_exception(*a)  # never fail silently
    from teto_core import storage
    if storage.load_settings().get("moogle_record_mode"):
        os.environ["MYTETO_RECORD"] = "1"
    cache.trim()                                                  # stray cache from an old run: gone before we start
    app = QApplication(sys.argv)
    app.setApplicationName("MyTeto")
    app.setQuitOnLastWindowClosed(False)
    w = TetoWindow()
    screen = app.primaryScreen().availableGeometry()

    def home():
        w.move(screen.right() - w.width() - 30, screen.bottom() - w.height() - 30)

    w.show()
    warm_up(w.provider())                                          # open the HTTPS connection before the first question
    pos = w.settings.get("moogle_pos")
    if isinstance(pos, list) and len(pos) == 2 and screen.contains(QPoint(pos[0] + 10, pos[1] + 10)):
        w.move(pos[0], pos[1])
    else:
        home()
    w.raise_()
    w.wake()

    # Tool windows have no taskbar button, so give Teto a tray icon to find / quit it.
    tray = QSystemTrayIcon(QIcon(w.sheet.frames["idle"][0]), app)
    tray_menu = QMenu()
    tray_menu.addAction("Show Teto", lambda: (home(), w.show(), w.raise_()))
    tray_menu.addAction("Quit", app.quit)
    tray.setContextMenu(tray_menu)
    tray.setToolTip(f"MyTeto {VERSION}")
    tray.show()
    print(f"{w.ch.name} {VERSION} is running at {w.pos().x()},{w.pos().y()} (tray icon: Show / Quit). Ctrl+C to stop.")
    app.aboutToQuit.connect(cache.clear)                          # leave nothing behind
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
