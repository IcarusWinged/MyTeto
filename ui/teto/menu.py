"""Right-click context menu."""
from __future__ import annotations

from PySide6.QtGui import QActionGroup
from PySide6.QtWidgets import QApplication, QMenu

from avatar import quality as avatar_quality
from teto_core import cache, storage


class MenuMixin:
    def _set_record_mode(self, on: bool):
        storage.save_settings(moogle_record_mode=bool(on))
        self.settings["moogle_record_mode"] = bool(on)
        self.say("Recording mode on after restart" if on else "Recording mode off after restart", 4000)

    def contextMenuEvent(self, e):
        m = QMenu(self)
        m.addAction("Settings…", self.open_settings)
        m.addAction("Light mode" if self.theme == "dark" else "Dark mode",
                    lambda: self.set_theme("light" if self.theme == "dark" else "dark"))
        bub = m.addAction("Speech bubble")
        bub.setCheckable(True)
        bub.setChecked(self.bubble_on)
        bub.toggled.connect(self.set_bubble)
        box = m.addAction("Typing box")
        box.setCheckable(True)
        box.setChecked(self.chat_box_on)
        box.toggled.connect(self.set_chat_box)
        m.addAction("Smaller answer box" if self.expanded else "Bigger answer box", self.toggle_expanded)
        m.addAction("Open chat box", self.open_chat)
        chat = m.addMenu("Chat")
        chat.addAction("Clear chat", self.new_chat)
        chat.addAction("Save chat to chat.txt", self.save_chat)
        chat.addAction("Save to chat.txt and clear", lambda: self.save_chat(clear=True))
        chat.addAction("Open chat.txt", self.open_chat_file)
        auto = chat.addAction("Auto-save every answer")
        auto.setCheckable(True)
        auto.setChecked(self.autosave_chat)
        auto.toggled.connect(self._set_autosave)
        key = m.addMenu("API key")
        key.addAction("Paste API key…", self.paste_api_key)
        key.addAction("Use key from clipboard", self.use_clipboard_key)
        if hasattr(self.sprite, "avatar"):                    # 3D avatar running (not the still-picture fallback)
            qm = m.addMenu("Avatar quality")
            group = QActionGroup(qm)
            for mode, label in avatar_quality.LABELS.items():
                act = qm.addAction(label, lambda mode=mode: self.set_avatar_quality(mode))
                act.setCheckable(True)
                act.setChecked(mode == self.avatar_quality)
                group.addAction(act)
        rec = m.addAction("Recording mode (restart to apply)")
        rec.setCheckable(True)
        rec.setChecked(bool(self.settings.get("moogle_record_mode")))
        rec.toggled.connect(self._set_record_mode)
        m.addAction(f"Clear cache ({cache.usage() / 1048576:.1f} MB)", cache.clear)
        anim = m.addMenu("Play animation")
        for n in (self.ch.menu_anims or self.sheet.anims):
            if n in self.sheet.anims:
                anim.addAction(n.replace("_", " ").capitalize(), lambda n=n: self.play(n, "sleep" if n == "sleep" else "idle"))
        m.addSeparator()
        m.addAction("Quit", QApplication.quit)
        m.exec(e.globalPos())
