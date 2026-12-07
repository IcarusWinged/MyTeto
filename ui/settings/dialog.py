"""The Settings dialog shell: frameless card, tab bar, Apply / Save logic. Each tab lives in ui/settings/pages/."""
from __future__ import annotations

import copy

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QIcon
from PySide6.QtWidgets import (QApplication, QDialog, QFrame, QGraphicsDropShadowEffect, QGridLayout, QHBoxLayout, QLabel,
                               QPushButton, QStackedWidget, QToolButton, QVBoxLayout, QWidget)

from teto_core import storage
from teto_core.providers import PROVIDERS
from services.workers import DEFAULT_CUSTOM_URL, ModelsWorker, provider_for, warm_up
from ui.color_widgets import ColorOpacity
from ui.fonts import apply_app_font
from ui.icons import TAB_ICON, IconLabel, pixel_icon
from ui.settings.pages import character, chat, look, model
from ui.styles import dialog_css

PAGES = (model, look, character, chat)      # tab order; add a module with TITLE + build(dlg, grid) to add a tab


class SettingsDialog(QDialog):
    def __init__(self, moogle):
        super().__init__(moogle)
        self.m = moogle
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setStyleSheet(dialog_css(moogle.style))
        self.drag = None
        self._placed = False
        self._saved_styles = copy.deepcopy(moogle.styles)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 16, 16, 16)
        self.card = QFrame(objectName="card")
        self.card.setFixedWidth(440)
        shadow = QGraphicsDropShadowEffect(blurRadius=28, xOffset=0, yOffset=6)
        shadow.setColor(QColor(0, 0, 0, 120))
        self.card.setGraphicsEffect(shadow)
        outer.addWidget(self.card)
        col = QVBoxLayout(self.card)
        col.setContentsMargins(16, 12, 16, 14)
        col.setSpacing(8)

        head = QHBoxLayout()
        head.addWidget(QLabel("Settings", objectName="title"))
        head.addStretch()
        x = QToolButton(objectName="close", text="✕")
        x.setCursor(Qt.PointingHandCursor)
        x.clicked.connect(self.reject)
        head.addWidget(x)
        col.addLayout(head)

        # ---- tab bar + pages, so only one group of settings is on screen at a time
        tabs = QHBoxLayout()
        tabs.setSpacing(6)
        self.stack = QStackedWidget()
        self.tab_buttons = []
        col.addLayout(tabs)
        col.addWidget(self.stack)
        for mod in PAGES:
            mod.build(self, self._add_page(mod.TITLE, tabs))

        self.show_tab(0)
        self.refresh_icons()

        buttons = QHBoxLayout()
        buttons.addStretch()
        for text, slot, primary in (("Cancel", self.reject, False), ("Apply", self.apply, False),
                                    ("Save", self._ok, True)):
            b = QPushButton(text)
            if primary:
                b.setObjectName("primary")
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, f=slot: f())
            buttons.addWidget(b)
        col.addSpacing(4)
        col.addLayout(buttons)
        self._provider_changed()
        self.reload_theme()

    def _add_page(self, title, tabs):
        """New tab: a grid page in the stack plus its button in the tab bar."""
        w = QWidget()
        g = QGridLayout(w)
        g.setContentsMargins(0, 6, 0, 0)
        g.setHorizontalSpacing(10)
        g.setVerticalSpacing(9)
        g.setColumnStretch(1, 1)
        g.setColumnMinimumWidth(0, 132)
        g.setRowStretch(99, 1)
        idx = self.stack.addWidget(w)
        b = QPushButton(title, objectName="tab")
        b.setProperty("icon_name", TAB_ICON.get(title))
        b.setCheckable(True)
        b.setCursor(Qt.PointingHandCursor)
        b.clicked.connect(lambda _=False, i=idx: self.show_tab(i))
        tabs.addWidget(b)
        self.tab_buttons.append(b)
        g._r = 0
        return g

    # --- frameless window niceties
    def showEvent(self, e):
        if not self._placed:
            self._placed = True
            scr = QApplication.primaryScreen().availableGeometry()
            self.adjustSize()
            self.move(scr.center() - self.rect().center())
        super().showEvent(e)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.drag = e.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, e):
        if self.drag is not None and e.buttons() & Qt.LeftButton:
            self.move(e.globalPosition().toPoint() - self.drag)

    def mouseReleaseEvent(self, e):
        self.drag = None

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.reject()
        else:
            super().keyPressEvent(e)

    # --- behavior
    def show_tab(self, i):
        self.stack.setCurrentIndex(i)
        for n, b in enumerate(self.tab_buttons):
            b.setChecked(n == i)

    def reload_theme(self):
        """The theme was toggled: show that theme's colors and restyle this panel to match."""
        st = self.m.style
        for w, key in ((self.bubble_bg, "bubble_bg"), (self.bubble_fg, "bubble_fg"), (self.input_bg, "input_bg"),
                       (self.input_fg, "input_fg"), (self.glow, "glow")):
            (w.set_value if isinstance(w, ColorOpacity) else w.set_color)(st[key])
        self.font.blockSignals(True)
        self.font.setValue(int(st["font"]))
        self.font.blockSignals(False)
        self.font_val.setText(f"{self.font.value()} px")
        self.setStyleSheet(dialog_css(st))
        self.refresh_icons()
        self.light_btn.setChecked(self.m.theme == "light")
        self.dark_btn.setChecked(self.m.theme == "dark")

    def _pid(self):
        return self.provider.currentData()

    def _provider_changed(self):
        pid = self._pid()
        is_custom = pid == "custom"
        self.url.setVisible(is_custom)
        self.url_label.setVisible(is_custom)
        self.model.clear()
        saved = self.m.models.get(pid, "")
        if saved:
            self.model.addItem(saved)
        self.model.setCurrentText(saved)
        has = bool(storage.get_key(PROVIDERS[pid]))
        self.key.clear()
        self.key.setPlaceholderText("saved - type to replace" if has else "paste your key")
        self.key_state.setText("✓ key saved" if has else
                               ("key optional for local servers" if is_custom else
                                "get one at " + PROVIDERS[pid].key_url))
        self.status.setText("")

    def _remove_key(self):
        try:
            storage.set_key(PROVIDERS[self._pid()], "")
            self.m._key_cache.clear()
        except (ValueError, OSError) as exc:
            self.status.setText(str(exc))
        self._provider_changed()

    def _fetch(self):
        pid = self._pid()
        key = self.key.text().strip() or storage.get_key(PROVIDERS[pid]) or ("none" if pid == "custom" else None)
        if not key:
            self.status.setText("Add an API key first.")
            return
        self.status.setText("Fetching models…")
        self.fetch.setEnabled(False)
        w = self.worker = ModelsWorker(provider_for(pid, self.url.text()), key, self)
        w.models.connect(self._got_models)
        w.failed.connect(lambda m: (self.status.setText(m[:90]), self.fetch.setEnabled(True)))
        w.start()

    def _got_models(self, items):
        self.fetch.setEnabled(True)
        cur = self.model.currentText()
        self.model.clear()
        self.model.addItems([i + ("  · free" if free else "") for i, free in items])
        self.model.setCurrentText(cur)
        self.status.setText(f"{len(items)} models - pick one or type an id.")

    def _style_from_controls(self) -> dict:
        return {"bubble_bg": self.bubble_bg.value(), "bubble_fg": self.bubble_fg.value(),
                "input_bg": self.input_bg.value(), "input_fg": self.input_fg.value(),
                "font": self.font.value(), "glow": self.glow.value()}

    def refresh_icons(self):
        """Dark outlines turn light on dark boxes so the pixel icons stay readable in both themes."""
        dark = QColor(self.m.style["bubble_fg"]).lightness() > 128
        for lab in self.findChildren(IconLabel):
            lab.refresh(dark)
        for b in self.tab_buttons:
            name = b.property("icon_name")
            if name:
                b.setIcon(QIcon(pixel_icon(name, 1, dark)))

    def _preview(self):
        """Show colors / opacity / glow on the real widget right away (saved only by Apply or Save)."""
        m = self.m
        m.style = m.styles[m.theme] = self._style_from_controls()
        m.apply_style()
        self.setStyleSheet(dialog_css(m.style))
        self.refresh_icons()

    def reject(self):
        m = self.m
        apply_app_font(m.font_family)                    # throw away an unsaved font preview
        m.styles = copy.deepcopy(self._saved_styles)     # throw away unsaved preview changes
        m.style = m.styles[m.theme]
        m.apply_style()
        super().reject()

    def apply(self):
        m, pid = self.m, self._pid()
        new_key = self.key.text().strip()
        if new_key:
            try:
                storage.set_key(PROVIDERS[pid], new_key)
                m._key_cache.clear()
            except (ValueError, OSError) as exc:
                self.status.setText(f"Key not saved: {exc}"[:90])
                return
        m.pid = pid
        m.custom_url = self.url.text().strip() or DEFAULT_CUSTOM_URL
        model = self.model.currentText().split("  ·")[0].strip()
        if model:
            m.models[pid] = model
        m.name = self.name.text().strip()[:40] or "friend"
        m.style = m.styles[m.theme] = self._style_from_controls()
        m.scale = self.size.currentData()
        m.font_family = self.family.currentData()
        m._set_autosave(bool(self.autosave.currentData()), announce=False)
        m.speaker.set_enabled(bool(self.tts.currentData()))
        m.speaker.set_voice(self.voice.currentData() or "")
        m.speaker.set_pitch(self.pitch.currentData())
        m.set_avatar_quality(self.avatar_quality.currentData())
        apply_app_font(m.font_family)
        storage.save_settings(moogle_font=m.font_family, moogle_provider=pid, moogle_models=m.models, moogle_custom_url=m.custom_url,
                              moogle_name=m.name, moogle_styles=m.styles, moogle_theme=m.theme, moogle_size=m.scale,
                              moogle_tts=m.speaker.enabled, moogle_voice=m.speaker.voice_name, moogle_voice_pitch=m.speaker.pitch)
        self._saved_styles = copy.deepcopy(m.styles)
        m.apply_style()
        m.sprite.set_scale(m.scale * m.sheet.size_factor)
        m._apply_layout_mode()
        warm_up(m.provider())
        self.setStyleSheet(dialog_css(m.style))  # the panel follows the colors you picked
        self.refresh_icons()
        self._provider_changed()
        self.status.setText("Applied ✓")

    def _ok(self):
        self.apply()
        self.accept()
