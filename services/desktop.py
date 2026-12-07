"""Desktop size, straight from the OS (via Qt's screen list, with a Win32 fallback)."""
from __future__ import annotations

import sys

from PySide6.QtCore import QRect
from PySide6.QtGui import QGuiApplication


def desktop_rect() -> QRect:
    """Bounding rectangle of ALL monitors (the virtual desktop), in the same coordinates windows use."""
    rect = QRect()
    for screen in QGuiApplication.screens():
        rect = rect.united(screen.geometry())
    if rect.isValid() and rect.width() > 0:
        return rect
    if sys.platform == "win32":
        try:
            import ctypes

            u = ctypes.windll.user32          # SM_X/YVIRTUALSCREEN = 76/77, SM_CX/CYVIRTUALSCREEN = 78/79
            r = QRect(u.GetSystemMetrics(76), u.GetSystemMetrics(77), u.GetSystemMetrics(78), u.GetSystemMetrics(79))
            if r.width() > 0 and r.height() > 0:
                return r
        except (AttributeError, OSError):
            pass
    return QRect(0, 0, 1920, 1080)


RECORD_BG = "#2b2b3a"


def record_mode() -> bool:
    """Recording-friendly mode: opaque window that shows in the taskbar, so any screen recorder can capture it.
    python main.py --record   or   right-click > Recording mode (restart)."""
    import os

    return os.environ.get("MYTETO_RECORD") == "1"


def make_capturable(widget) -> None:
    """Windows: make sure this window is NOT excluded from screen capture (WDA_NONE), whatever any other app set."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.user32.SetWindowDisplayAffinity(int(widget.winId()), 0)
    except (AttributeError, OSError, ValueError):
        pass
