"""AvatarView: the one Qt widget the rest of the app uses to show and drive the 3D character.

Import this module BEFORE creating QApplication (QtWebEngine requires it), and call
avatar.chromium.apply() before that too.
"""
from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import quote

from PySide6.QtCore import QObject, QEvent, QPoint, QTimer, Qt, Signal
from PySide6.QtGui import QColor, QContextMenuEvent, QCursor
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile, QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView

from avatar import config
from avatar import quality as quality_presets
from avatar.server import AssetServer


class _LoggingPage(QWebEnginePage):
    """Routes the page's console.log('[avatar] ...') lines to a Python callback."""

    def __init__(self, on_line, profile, parent=None):
        super().__init__(profile, parent)
        self._on_line = on_line

    def javaScriptConsoleMessage(self, level, message, line, source):
        if message.startswith(config.LOG_PREFIX):
            self._on_line(message[len(config.LOG_PREFIX):])


class _DragFilter(QObject):
    """The web view swallows mouse events, so window dragging is done by filtering them on its render widget."""

    def __init__(self, window, parent=None):
        super().__init__(parent)
        self.window, self._grab = window, None

    def eventFilter(self, obj, ev):
        t = ev.type()
        if t == QEvent.Type.MouseButtonPress and ev.button() == Qt.MouseButton.LeftButton:
            self._grab = ev.globalPosition().toPoint() - self.window.frameGeometry().topLeft()
        elif t == QEvent.Type.MouseMove and self._grab is not None and ev.buttons() & Qt.MouseButton.LeftButton:
            self.window.move(ev.globalPosition().toPoint() - self._grab)
            return True
        elif t == QEvent.Type.MouseButtonRelease:
            self._grab = None
        return False


class _ForwardFilter(QObject):
    """Hands mouse events on the web view's render widget to `target` (the main window), so the window's own
    drag / click / right-click menu code keeps working unchanged."""

    def __init__(self, target, parent=None):
        super().__init__(parent)
        self.target = target

    def eventFilter(self, obj, ev):
        t = ev.type()
        if t == QEvent.Type.MouseButtonPress:
            self.target.mousePressEvent(ev)
            return True
        if t == QEvent.Type.MouseMove:
            self.target.mouseMoveEvent(ev)
            return True
        if t == QEvent.Type.MouseButtonRelease:
            self.target.mouseReleaseEvent(ev)
            if ev.button() == Qt.MouseButton.RightButton:
                ctx = QContextMenuEvent(QContextMenuEvent.Reason.Mouse, ev.position().toPoint(), ev.globalPosition().toPoint())
                self.target.contextMenuEvent(ctx)
            return True
        if t == QEvent.Type.MouseButtonDblClick:
            self.target.mouseDoubleClickEvent(ev)
            return True
        return False


class AvatarView(QWebEngineView):
    ready = Signal()           # model loaded, first frame about to draw
    failed = Signal(str)       # page reported an error

    def __init__(self, model: Path | None = None, parent=None, debug: bool = False, quality: str = quality_presets.DEFAULT):
        super().__init__(parent)
        self.quality = quality_presets.normalize(quality)
        self.model_path = Path(model) if model else config.find_model()
        self.is_ready = False
        self.suspended = False
        self._pending = 0
        self._debug = debug

        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet("background: transparent;")
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        # Off-the-record profile: nothing is written to disk, the HTTP cache lives in RAM and is capped.
        self._profile = QWebEngineProfile()          # no parent: it must outlive the page (see destroyed below)
        self._profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.MemoryHttpCache)
        self._profile.setHttpCacheMaximumSize(16 * 1024 * 1024)
        self._profile.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.NoPersistentCookies)
        page = _LoggingPage(self._on_line, self._profile, self)
        page.destroyed.connect(self._profile.deleteLater)
        page.renderProcessTerminated.connect(self._render_died)
        page.setBackgroundColor(QColor(0, 0, 0, 0))
        self.setPage(page)
        s = page.settings()
        s.setAttribute(QWebEngineSettings.WebAttribute.ShowScrollBars, False)
        s.setAttribute(QWebEngineSettings.WebAttribute.LocalStorageEnabled, False)
        s.setAttribute(QWebEngineSettings.WebAttribute.PluginsEnabled, False)
        s.setAttribute(QWebEngineSettings.WebAttribute.JavascriptCanAccessClipboard, False)

        self._server = AssetServer({"/models/": self.model_path.parent, "/": config.WEB_DIR})
        self.restarts = 0                         # how many times the watchdog had to reload a stuck / crashed page
        self._url = ""
        self._pending = 0                         # unanswered health checks in a row
        self._watch = QTimer(self)
        self._watch.setInterval(config.WATCHDOG_MS)
        self._watch.timeout.connect(self._check_health)
        self._look = QTimer(self)
        self._look.setInterval(config.LOOK_POLL_MS)
        self._look.timeout.connect(self._send_cursor)
        self.resize(*config.DEFAULT_SIZE)

    # ---- lifecycle -------------------------------------------------------------------------
    def load_avatar(self) -> None:
        base = self._server.start()
        url = f"{base}/index.html?model={quote('/models/' + self.model_path.name)}&quality={quality_presets.js_value(self.quality)}"
        if self._debug:
            url += "&debug=1"
        self._url = url
        self.load(url)
        self._watch.start()

    def follow_cursor(self, on: bool = True) -> None:
        self._look.start() if on else self._look.stop()

    def enable_window_drag(self, window) -> None:
        """Drag `window` by dragging the avatar (call after load_avatar; the render widget exists once loading starts)."""
        self._drag = _DragFilter(window, self)
        QTimer.singleShot(0, lambda: self.focusProxy() and self.focusProxy().installEventFilter(self._drag))

    def forward_mouse(self, target) -> None:
        """Route mouse events to `target` (call after load_avatar)."""
        self._forward = _ForwardFilter(target, self)
        QTimer.singleShot(0, lambda: self.focusProxy() and self.focusProxy().installEventFilter(self._forward))

    def suspend(self) -> None:
        """The avatar was hidden: stop following the cursor and freeze the page (no CPU use).
        Known limit: each hide/show cycle of a web view costs some RAM in Qt WebEngine, so switching
        characters dozens of times in one session grows memory; restart the app to reset it."""
        self._look.stop()
        self.suspended = True
        self._pending = 0
        self.hide()
        self.page().setLifecycleState(QWebEnginePage.LifecycleState.Frozen)

    def resume(self) -> None:
        self.suspended = False
        self.page().setLifecycleState(QWebEnginePage.LifecycleState.Active)
        self.show()

    def shutdown(self) -> None:
        """Stop the timers and the local server (also done on close)."""
        self._look.stop()
        self._watch.stop()
        self._server.stop()

    def closeEvent(self, ev):
        self.shutdown()
        super().closeEvent(ev)

    # ---- page -> Python --------------------------------------------------------------------
    def _on_line(self, text: str) -> None:
        if text == "ready":
            self.is_ready = True
            self.ready.emit()
        elif text.startswith("error"):
            self.failed.emit(text[5:].strip())

    # ---- Python -> page (every call goes through _call; args are JSON-encoded, never string-built) ----
    def _call(self, method: str, *args) -> None:
        if not self.is_ready:
            return
        self.page().runJavaScript(f"window.avatar.{method}({', '.join(json.dumps(a) for a in args)})")

    def set_emotion(self, name: str, strength: float = 1.0) -> None:
        self._call("setEmotion", name, strength)

    def set_talking(self, on: bool) -> None:
        self._call("setTalking", bool(on))

    def pulse_mouth(self, vowel: str, strength: float = 0.8) -> None:
        self._call("mouth", vowel, strength)

    def gesture(self, name: str) -> None:
        self._call("gesture", name)

    def play(self, name: str) -> None:
        """Logical animation name (idle, think, talk, happy, sad, shock, ...), same words the sprite characters use."""
        self._call("play", name)

    def look_at(self, nx: float, ny: float) -> None:
        self._call("lookAt", nx, ny)

    def set_quality(self, mode: str) -> None:
        """'auto' | 'high' | 'medium' | 'low' (see avatar/quality.py); takes effect immediately."""
        self.quality = quality_presets.normalize(mode)
        self._call("setQualityMode", quality_presets.js_value(self.quality))

    def set_spring_bones(self, on: bool) -> None:
        self._call("setSpringBones", bool(on))

    # ---- watchdog: a stuck or crashed page is reloaded instead of leaving a frozen avatar ---------
    def _check_health(self) -> None:
        if self.suspended or not self._url or not self.is_ready:   # loading a 16 MB model can legitimately take a while
            return
        if self._pending >= config.WATCHDOG_MISSES:
            return self.reload_avatar("page stopped answering")
        self._pending += 1
        self.page().runJavaScript("1", lambda _r: setattr(self, "_pending", 0))

    def _render_died(self, status, code) -> None:
        self.reload_avatar(f"render process ended ({status})")

    def reload_avatar(self, why: str = "") -> bool:
        """Reload the page (at most config.WATCHDOG_MAX_RESTARTS times per session). True if it was reloaded."""
        if self.restarts >= config.WATCHDOG_MAX_RESTARTS or not self._url:
            return False
        self.restarts += 1
        self._pending = 0
        self.is_ready = False
        print(f"[avatar] reloading ({why}) #{self.restarts}")
        self.page().setLifecycleState(QWebEnginePage.LifecycleState.Active)
        self.load("about:blank")                  # drop the old WebGL context and textures first ...
        QTimer.singleShot(700, lambda: self.load(self._url) if self._url else None)   # ... then start fresh
        return True

    def request_info(self, callback) -> None:
        if self.is_ready:
            # JSON string both ways: Qt drops results that contain undefined / odd values, a string always arrives
            self.page().runJavaScript("JSON.stringify(window.avatar.info())",
                                      lambda text: callback(json.loads(text) if text else {}))

    def _send_cursor(self) -> None:
        win = self.window()
        c = win.mapFromGlobal(QCursor.pos()) if win else QPoint()
        w, h = max(1, self.width()), max(1, self.height())
        nx = (c.x() - w / 2) / (w * 1.5)     # reaches +-1 at 1.5 window widths away
        ny = -(c.y() - h / 2) / (h * 1.5)
        self.look_at(max(-1, min(1, nx)), max(-1, min(1, ny)))
