"""The 3D avatar as the main window sees it.

VrmSheet     animation table (anims / frames / resolve / has). Each "animation" is a name the
             avatar page understands (avatar/web/js/states.js); fps * frames only sets how long a one-shot lasts.
VrmSpriteView setting `.anim` plays the matching avatar state; ThumbnailSpriteView is the no-WebGL fallback.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPixmap
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from PySide6.QtGui import QGuiApplication

from avatar import sizing
from avatar.lipsync import strength_of, vowel_of
from avatar.thumbnail import read_thumbnail
from avatar.view import AvatarView

FPS = 10
# name -> (seconds, loops). Loops keep going until Teto plays something else; one-shots end and chain to `then`.
ANIMS = {
    "idle": (0.1, True), "sleep": (0.1, True), "think": (0.1, True),
    "talk": (0.1, True), "talk_smile": (0.1, True), "talk_angry": (0.1, True), "talk_sad": (0.1, True),
    "blink": (0.4, False), "happy": (2.2, False), "wave": (1.9, False), "sad": (2.2, False),
    "shock": (1.5, False), "curse": (1.8, False), "blush": (2.2, False),
}


class VrmSheet:
    smooth = True
    facing = None
    size_factor = 1.0
    fw, fh = 64, 76           # virtual frame size: the view is (fw, fh) * scale pixels (192x228 at the default 3x)

    def __init__(self, model: Path, aliases: dict | None = None):
        self.model = Path(model)
        if not self.model.is_file():
            raise FileNotFoundError(self.model)
        self.aliases = dict(aliases or {})
        self.anims = {n: {"frames": max(1, round(sec * FPS)), "fps": FPS, "loop": loop} for n, (sec, loop) in ANIMS.items()}
        thumb = QPixmap()
        data = read_thumbnail(self.model)
        if not (data and thumb.loadFromData(data)):
            thumb = QPixmap(64, 64)
            thumb.fill(QColor("#d6264a"))
        self.frames = {n: [thumb] for n in self.anims}        # one placeholder frame: tray icon, chat header, picker

    def resolve(self, name: str) -> str:
        if name in self.anims:
            return name
        real = self.aliases.get(name)
        return real if real in self.anims else "idle"

    def has(self, name: str) -> bool:
        return name in self.anims or self.aliases.get(name) in self.anims


class VrmSpriteView(QWidget):
    failed = Signal(str)       # the avatar page could not start (e.g. no WebGL): Teto falls back to a pixel character

    def __init__(self, sheet: VrmSheet, scale: float, glow: str = "", quality: str = "low"):
        super().__init__()
        self.sheet, self._anim, self.index, self.flip = sheet, "idle", 0, False
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.avatar = AvatarView(sheet.model, self, quality=quality)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.avatar)
        self.avatar.ready.connect(lambda: self.avatar.play(self._anim))   # states set before the page was ready
        self.avatar.failed.connect(self.failed)
        self.set_scale(scale)
        self.avatar.load_avatar()
        self.avatar.follow_cursor(True)

    # ---- interface used by the main window ----------------------------------------------------
    @property
    def anim(self) -> str:
        return self._anim

    @anim.setter
    def anim(self, name: str) -> None:
        self._anim = name
        self.avatar.play(name)

    def set_scale(self, scale: float) -> None:
        screen = QGuiApplication.primaryScreen()
        avail_h = screen.availableGeometry().height() if screen else 768
        self.setFixedSize(*sizing.fit(self.sheet.fw, self.sheet.fh, scale, avail_h))   # never huge on a small laptop

    def set_glow(self, color: str) -> None:        # a 3D model needs no outline glow
        pass

    # ---- extras Teto uses when they exist ------------------------------------------------
    def attach_owner(self, owner) -> None:
        """Let the main window handle drag / click / right-click on the avatar."""
        self.avatar.forward_mouse(owner)

    def set_quality(self, mode: str) -> None:
        self.avatar.set_quality(mode)

    def set_emotion(self, emotion: str) -> None:
        self.avatar.set_emotion(emotion)

    def pulse_text(self, text: str) -> None:
        v = vowel_of(text)
        if v:
            self.avatar.pulse_mouth(v, strength_of(text))

    def set_talking(self, on: bool) -> None:
        self.avatar.set_talking(on)

    def suspend(self) -> None:
        self.avatar.suspend()

    def resume(self) -> None:
        self.avatar.resume()
        self.avatar.follow_cursor(True)

    def shutdown(self) -> None:
        self.avatar.shutdown()


class ThumbnailSpriteView(QLabel):
    """Fallback when the 3D page cannot start (no WebGL): the model's own preview picture, same interface as
    VrmSpriteView so the main window needs no special cases."""

    def __init__(self, sheet: VrmSheet, scale: float):
        super().__init__()
        self.sheet, self._anim, self.index, self.flip = sheet, "idle", 0, False
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAlignment(Qt.AlignCenter)
        self.set_scale(scale)

    anim = property(lambda self: self._anim, lambda self, v: setattr(self, "_anim", v))

    def set_scale(self, scale: float) -> None:
        screen = QGuiApplication.primaryScreen()
        w, h = sizing.fit(self.sheet.fw, self.sheet.fh, scale, screen.availableGeometry().height() if screen else 768)
        self.setFixedSize(w, h)
        pm = self.sheet.frames["idle"][0]
        self.setPixmap(pm.scaled(w, h, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def set_glow(self, color: str) -> None: pass
    def attach_owner(self, owner) -> None: pass            # QLabel ignores the mouse, so the main window gets the events
    def set_emotion(self, emotion: str) -> None: pass
    def set_quality(self, mode: str) -> None: pass
    def pulse_text(self, text: str) -> None: pass
    def set_talking(self, on: bool) -> None: pass
    def shutdown(self) -> None: pass
