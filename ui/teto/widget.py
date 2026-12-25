"""The main window: layout, bubble, typing box, theme/character glue. Behaviour is split into mixins (see ui/teto/)."""
from __future__ import annotations

import os
import re

from PySide6.QtCore import QRect, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QIcon, QPainter, QRadialGradient
from PySide6.QtWidgets import QLineEdit, QToolButton, QVBoxLayout, QWidget

import characters
from teto_core import storage
from teto_core.providers import PROVIDERS
from services.desktop import RECORD_BG, desktop_rect, make_capturable, record_mode
from services.workers import DEFAULT_CUSTOM_URL, provider_for, tiny, warm_up
from ui.chat.window import ChatWindow
from ui.fonts import DEFAULT_FONT, apply_app_font
from ui.icons import pixel_icon, tinted_icon
from ui.teto.animation import AnimationMixin
from ui.teto.api_key import ApiKeyMixin
from ui.teto.constants import BUBBLE_MS, COMPACT_W, CORNER_BTN, EXPANDED_W
from ui.teto.conversation import ConversationMixin
from ui.teto.dragging import DragMixin
from ui.teto.menu import MenuMixin
from ui.teto.transcript import TranscriptMixin
from ui.settings.dialog import SettingsDialog
from ui.vrm_sprites import ThumbnailSpriteView, VrmSpriteView
from services.tts import Speaker
from avatar import quality as avatar_quality
from ui.styles import chat_css
from ui.theme import THEMES, btn_css, build_css, scaled, system_theme
from ui.widgets import ClickLabel


class TetoWindow(AnimationMixin, ConversationMixin, TranscriptMixin, DragMixin, MenuMixin, ApiKeyMixin, QWidget):
    def __init__(self):
        super().__init__()
        self.settings = storage.load_settings()
        self.chat_box_on = bool(self.settings.get("moogle_chat_box", True))      # typing box
        self.bubble_on = bool(self.settings.get("moogle_bubble", True))          # speech bubble
        s = self.settings
        self.ch, self.sheet = characters.load(s.get("moogle_character"))
        self.character = self.ch.id
        self.state, self.face_left = "idle", False
        self._key_cache: dict = {}
        self.settings_dialog: SettingsDialog | None = None
        self.messages: list[tuple[str, str, bool]] = []      # (name, text, mine) shown in the chat window
        self.chat_window: ChatWindow | None = None
        self.chat_mode = False                               # the current answer goes to the chat box, not the bubble
        self.code_question = False                           # the current question is about code (the only case with a long answer)
        self.code_pending = False                            # bubble says "code ready": a click opens the chat box
        self.transcript: list[tuple[str, str, str]] = []     # (time, who, text) of the current conversation
        self.autosave_chat = bool(s.get("moogle_autosave_chat", False))
        self.font_family = s.get("moogle_font") or DEFAULT_FONT
        apply_app_font(self.font_family)
        self.name = s.get("moogle_name") or s.get("username") or "friend"
        self.custom_url = s.get("moogle_custom_url") or DEFAULT_CUSTOM_URL
        self.models = dict(s.get("moogle_models") or {})
        saved = s.get("moogle_styles") or {}
        legacy = {k: v for k, v in (s.get("moogle_style") or {}).items() if k != "glow"}  # pre-theme settings
        self.styles = {t: {**base, **(legacy if t == "light" else {}), **(saved.get(t) or {})}
                       for t, base in THEMES.items()}
        self.theme = s.get("moogle_theme") if s.get("moogle_theme") in THEMES else system_theme()
        self.style = self.styles[self.theme]
        self.pid = s.get("moogle_provider")
        if self.pid not in PROVIDERS:
            self.pid = next((i for i, p in PROVIDERS.items() if storage.get_key(p)), "openrouter")
        self.scale = int(s.get("moogle_size", 3))
        self.avatar_quality = avatar_quality.normalize(os.environ.get("MYTETO_QUALITY") or s.get("moogle_avatar_quality"))
        self.expanded = bool(s.get("moogle_expanded", False))
        self.history: list[dict] = []
        self.worker = None
        self.settings_dialog = None
        self.reply, self.raw_reply, self.emotion_seen, self._derived_reply = "", "", None, ""   # answer text, answer incl. emotion tag, tag already applied
        self.drag_offset, self.moved, self.then = None, False, "idle"
        self.dragging, self.drag_dir, self.vx, self.last_x = False, "hold", 0.0, 0
        self.drag_still = QTimer(self, singleShot=True, interval=140, timeout=lambda: self._set_drag("hold"))

        if record_mode():             # opaque + taskbar button: capturable by every screen recorder
            self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        else:
            self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
            self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setWindowOpacity(1.0)  # the sprite itself is never see-through; opacity is set per box / glow in Settings

        lay = QVBoxLayout(self)
        lay.setContentsMargins(4, 4, 4, 4)
        lay.setSpacing(3)
        lay.setAlignment(Qt.AlignHCenter | Qt.AlignBottom)

        self.bubble = ClickLabel(wordWrap=True, textFormat=Qt.PlainText)  # Moogle's answer: top
        self.bubble.setTextInteractionFlags(Qt.NoTextInteraction)
        # fixed-height slot for the answer: the window never resizes (and so never jumps) per reply
        self.bubble_area = QWidget()
        ba = QVBoxLayout(self.bubble_area)
        ba.setContentsMargins(0, 0, 0, 0)
        ba.setAlignment(Qt.AlignBottom | Qt.AlignHCenter)
        ba.addWidget(self.bubble)
        lay.addWidget(self.bubble_area, 0, Qt.AlignHCenter)

        self.sprite = self._make_sprite()                                                            # character: middle
        lay.addWidget(self.sprite, 0, Qt.AlignHCenter)
        self.speaker = Speaker(bool(s.get("moogle_tts", False)), self, s.get("moogle_voice", ""), s.get("moogle_voice_pitch", 0.7))                             # OFF unless enabled in Settings
        self.speaker.speaking_changed.connect(self._on_speaking)
        self.expand_btn = QToolButton(self, text="⤢")
        self.gear_btn = QToolButton(self, text="⚙")
        self.theme_btn = QToolButton(self)
        self.theme_btn.clicked.connect(lambda: self.set_theme("light" if self.theme == "dark" else "dark"))
        self.corner_buttons = (
            (self.expand_btn, "Bigger / smaller answer box"), (self.gear_btn, "Settings"),
            (self.theme_btn, "Dark / light mode"))
        for b, tip in self.corner_buttons:
            b.setCursor(Qt.PointingHandCursor)
            b.setToolTip(tip)
            b.setFixedSize(CORNER_BTN, CORNER_BTN)
        self.expand_btn.clicked.connect(self.toggle_expanded)
        self.gear_btn.clicked.connect(self.open_settings)

        self.mini_input = QLineEdit(placeholderText=self.ch.lines["placeholder"])  # typing box: bottom, always
        lay.addWidget(self.mini_input, 0, Qt.AlignHCenter)
        self.mini_input.returnPressed.connect(self._enter)

        self.timer = QTimer(self, timeout=self._tick)
        self.bubble_timer = QTimer(self, singleShot=True, timeout=lambda: self.say(""))
        self.behavior = QTimer(self, timeout=self._random_behavior)
        self.sleep_timer = QTimer(self, singleShot=True, timeout=lambda: self.play("sleep", "sleep"))
        self.behavior.start(6000)
        self.watchdog = QTimer(self, singleShot=True, timeout=self._timed_out)
        self.bubble.clicked.connect(self._bubble_clicked)

        self.apply_style()
        self._apply_layout_mode()
        self.play("idle")
        QTimer.singleShot(0, self._post_boot)   # window is already up; the slow bits run right after

    def _post_boot(self):
        warm_up(self.provider())  # open the HTTPS connection now so the first answer is fast
        self.say(self.ch.lines["hello"] if self._has_key() else self.ch.lines["need_key"], 5000)


    # ---------------------------------------------------------- avatar
    def _make_sprite(self):
        sprite = VrmSpriteView(self.sheet, self.scale * self.sheet.size_factor, self.style["glow"], self.avatar_quality)
        sprite.attach_owner(self)                        # its web view swallows mouse events, hand them to us
        sprite.failed.connect(self._avatar_failed)
        return sprite

    def set_avatar_quality(self, mode: str, remember: bool = True):
        """'auto' | 'high' | 'medium' | 'low'. Applies at once; remembered unless MYTETO_QUALITY forces it."""
        self.avatar_quality = avatar_quality.normalize(mode)
        if remember:
            storage.save_settings(moogle_avatar_quality=self.avatar_quality)
        self.sprite.set_quality(self.avatar_quality)

    def _avatar_failed(self, reason: str):
        """No WebGL / page error: show the model's thumbnail instead of an invisible avatar. Chat keeps working."""
        print("avatar error:", reason)
        if isinstance(self.sprite, ThumbnailSpriteView):
            return
        old, new = self.sprite, ThumbnailSpriteView(self.sheet, self.scale * self.sheet.size_factor)
        self.layout().replaceWidget(old, new)
        old.shutdown()
        old.hide()
        old.deleteLater()
        self.sprite = new
        new.show()
        self.say("The 3D avatar could not start on this PC (no WebGL), so you get a still picture. Chat still works.", 8000)

    def _on_speaking(self, speaking: bool):
        """Voice is on: keep the mouth moving while the system voice talks."""
        if hasattr(self.sprite, "set_talking"):
            self.sprite.set_talking(speaking)

    def paintEvent(self, e):
        """Recording mode only: an opaque window can't be see-through, so a red glow centred on her, heaviest right behind her, fades out
        into the dark backdrop (the transparent look, without anything a recorder can't capture)."""
        if not record_mode():
            return super().paintEvent(e)
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(RECORD_BG))
        sp = self.sprite.geometry()
        c = sp.center()
        r = QRadialGradient(c.x(), c.y(), self.width() * 0.47)   # ends well inside the window: never touches the edges
        for pos, a in ((0.0, 235), (0.4, 160), (0.75, 60), (1.0, 0)):
            r.setColorAt(pos, QColor(225, 20, 45, a))
        p.fillRect(self.rect(), r)
        p.end()

    def showEvent(self, e):
        make_capturable(self)
        super().showEvent(e)

    def closeEvent(self, e):
        self.sprite.shutdown()
        super().closeEvent(e)

    def apply_style(self):
        bubble_css, input_css = build_css(self.style)
        self.bubble.setStyleSheet(bubble_css)
        self.mini_input.setStyleSheet(input_css)
        for b, _ in self.corner_buttons:
            b.setStyleSheet(btn_css(self.style))
        self._corner_icons()
        self.sprite.set_glow(self.style["glow"])
        if getattr(self, "chat_window", None) and self.chat_window.isVisible():
            self.chat_window.restyle()

    def _corner_icons(self):
        """Pixel-art icons on the three little buttons, tinted like the typing-box text."""
        fg = QColor(self.style["input_fg"])
        fg.setAlpha(255)
        for b, name in ((self.expand_btn, "shrink" if self.expanded else "expand"), (self.gear_btn, "gear"),
                        (self.theme_btn, "sun" if self.theme == "dark" else "moon")):  # shows what a click switches to
            b.setText("")
            b.setIconSize(QSize(12, 12))                      # small 1x pixel icons: the buttons stay out of the way
            if name == "sun":   # the sun keeps its own colours
                b.setIcon(QIcon(pixel_icon("sun", 1)))
            else:
                b.setIcon(tinted_icon(name, fg, 1))

    def set_theme(self, name: str):
        self.theme = name
        self.style = self.styles[name]
        storage.save_settings(moogle_theme=name)
        self.apply_style()
        if getattr(self, "settings_dialog", None):
            self.settings_dialog.reload_theme()

    # ---------------------------------------------------------- layout
    def _apply_layout_mode(self):
        geo = self.geometry()                            # where the sprite is now: it must not move
        w = EXPANDED_W if self.expanded else COMPACT_W
        self.bubble.setFixedWidth(w)
        self.bubble_area.setFixedSize(w, 140 if self.expanded else 104)
        self._fit_bubble()
        self.chat_box_on = getattr(self, "chat_box_on", bool(self.settings.get("moogle_chat_box", True)))
        self.mini_input.setFixedWidth(w if self.expanded else min(max(self.sprite.width(), 150), 240))
        self._corner_icons()
        for b, _ in self.corner_buttons:
            b.setVisible(self.bubble_on and (self.expanded or b is self.expand_btn))  # compact: only the expand button; the rest live in the menu
        self.mini_input.setVisible(self.chat_box_on)
        self.bubble_area.setVisible(self.bubble_on)
        self._reflow(geo)
        self._place_corner_buttons()

    def _place_corner_buttons(self):
        """Tiny buttons stacked in the window's top-right corner of the sprite row (right edge of the whole widget)."""
        x = self.width() - CORNER_BTN - 4
        y = self.sprite.y() + 2
        for i, (b, _) in enumerate(self.corner_buttons):
            b.move(x, y + (CORNER_BTN + 3) * i)
            b.raise_()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._place_corner_buttons()

    def _reflow(self, geo=None):
        """Resize to the content while keeping the sprite exactly where it is (same centre, same bottom edge)."""
        geo = geo or self.geometry()                 # must be the geometry from BEFORE the children changed size
        self.layout().activate()
        hint = self.layout().sizeHint()
        self.setFixedSize(hint)
        if self.isVisible():
            desk = desktop_rect()
            cx = geo.x() + geo.width() // 2          # the sprite is centred in the window, so this is the sprite's centre
            x = max(desk.left(), min(cx - hint.width() // 2, desk.right() - hint.width() + 1))
            y = max(desk.top(), geo.bottom() - hint.height() + 1)
            self.move(x, y)

    def set_chat_box(self, on: bool, remember: bool = True):
        """Show / hide the typing box only (right-click > "Typing box")."""
        self.chat_box_on = bool(on)
        if remember:
            storage.save_settings(moogle_chat_box=self.chat_box_on)
        self._apply_layout_mode()
        if self.chat_box_on:
            self.mini_input.setFocus()

    def set_bubble(self, on: bool, remember: bool = True):
        """Show / hide the speech bubble only (right-click > "Speech bubble"). Answers still go to the chat window / voice."""
        self.bubble_on = bool(on)
        if remember:
            storage.save_settings(moogle_bubble=self.bubble_on)
        if not self.bubble_on:
            self.bubble_timer.stop()
        self._apply_layout_mode()

    def toggle_expanded(self):
        self.expanded = not self.expanded
        storage.save_settings(moogle_expanded=self.expanded)
        self._apply_layout_mode()
        self.say(self.reply or self.bubble.text(), BUBBLE_MS)
        self.mini_input.setFocus()

    # ---------------------------------------------------------- bubble
    def say(self, text, ms=BUBBLE_MS):
        text = re.sub(r"(\S{22})(?=\S)", "\\1\u200b", text)     # let very long words wrap instead of escaping the bubble
        text = self._clip_to_room(text)
        self.bubble.setText(text)
        self._fit_bubble()
        self.bubble.setVisible(bool(text))
        self.bubble_area.setVisible(self.bubble_on)
        if text and ms:
            self.bubble_timer.start(ms)

    def _bubble_css(self) -> None:
        """Apply the bubble stylesheet only when it changed (re-styling the label on every streamed word was slow)."""
        css = build_css(self.style)[0]
        if self.bubble.styleSheet() != css:
            self.bubble.setStyleSheet(css)
            self.bubble.ensurePolished()

    def _clip_to_room(self, text: str) -> str:
        """Show as much of the answer as the bubble can hold at the CURRENT font size (bigger font -> fewer words),
        cut at a word boundary and ended with '…'. The full answer always stays in the chat box / chat.txt."""
        text = " ".join(text.split()) if "\n" not in text.strip() else text.strip()
        w, room = self.bubble.width(), self.bubble_area.height()
        if w <= 0 or not text:
            return tiny(text, 360 if self.expanded else 150)
        self._bubble_css()

        def fits(t: str) -> bool:
            self.bubble.setText(t)
            return self.bubble.heightForWidth(w) <= room

        if len(text) < 24 or fits(text):
            return text
        words = text.split(" ")
        lo, hi = 1, len(words)                       # most words that still fit together with the '…'
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if fits(" ".join(words[:mid]) + "…"):
                lo = mid
            else:
                hi = mid - 1
        return " ".join(words[:lo]).rstrip(",;:- ") + "…"

    def _fit_bubble(self):
        """Height = exactly the wrapped text (Qt's own heightForWidth, which includes the stylesheet padding)."""
        w, room = self.bubble.width(), self.bubble_area.height()
        self._bubble_css()
        need = self.bubble.heightForWidth(w) if w > 0 and self.bubble.text() else room
        self.bubble.setFixedHeight(min(need + 4, room))

    # ---------------------------------------------------------- settings helpers
    def provider(self):
        return provider_for(self.pid, self.custom_url)

    def _key(self):
        if self.pid not in self._key_cache:
            self._key_cache[self.pid] = storage.get_key(PROVIDERS[self.pid]) or ("none" if self.pid == "custom" else None)
        return self._key_cache[self.pid]

    def _has_key(self):
        return bool(self._key())

    def open_settings(self):
        """Non-modal: the chat box and Teto stay usable while Settings is open."""
        if self.settings_dialog:
            self.settings_dialog.raise_()
            self.settings_dialog.activateWindow()
            return
        dlg = self.settings_dialog = SettingsDialog(self)
        dlg.setAttribute(Qt.WA_DeleteOnClose)
        dlg.finished.connect(lambda _=0: setattr(self, "settings_dialog", None))
        dlg.show()
        dlg.raise_()
        dlg.activateWindow()

    # ---------------------------------------------------------- chat window
    @property
    def char_name(self) -> str:
        return self.ch.name

    def icon(self, name: str, ink: tuple | None = None) -> QIcon:
        """Chunky 2x pixel icon tinted like the typing-box text (or the given RGB ink)."""
        color = QColor(*ink) if ink else QColor(self.style["input_fg"])
        color.setAlpha(255)
        return tinted_icon(name, color, 2)

    def chat_css(self) -> str:
        return chat_css(self.style)

    def open_chat(self):
        if self.chat_window is None:
            self.chat_window = ChatWindow(self)
        win = self.chat_window
        win.refresh()                                       # no-op unless the look or the messages changed
        if not win.isVisible():
            desk = desktop_rect()
            x = self.x() - win.width() - 8
            if x < desk.left():
                x = min(self.x() + self.width() + 8, desk.right() - win.width())
            win.move(max(desk.left(), x), max(desk.top(), self.y() + self.height() - win.height()))
        win.set_busy(bool(self.worker))
        if not win.isVisible():
            win.show()
        win.raise_()
        win.activateWindow()
        win.input.setFocus()
        self.code_pending = False

    def _bubble_clicked(self):
        if self.bubble.text():
            self.open_chat()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.stop_reply()
        super().keyPressEvent(e)

    def mouseDoubleClickEvent(self, e):
        self.mini_input.setFocus()
        self.activateWindow()
