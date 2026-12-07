"""Paste an API key from the right-click menu (no need to open Settings). The key is never shown or logged."""
from __future__ import annotations

from PySide6.QtWidgets import QApplication, QInputDialog, QLineEdit

from teto_core import keys
from teto_core.providers import PROVIDERS


class ApiKeyMixin:
    def paste_api_key(self):
        """Small password box; Ctrl+V works in it."""
        provider = PROVIDERS[self.pid]
        text, ok = QInputDialog.getText(self, "API key", f"Paste your API key (it is saved for {provider.name}\nunless it clearly belongs to another provider):",
                                        QLineEdit.Password)
        if ok and text.strip():
            self._store_key(text)

    def use_clipboard_key(self):
        """One click: take the key straight from the clipboard."""
        text = QApplication.clipboard().text().strip()
        if not text:
            self.say("Your clipboard is empty. Copy the key first.", 4000)
            return
        self._store_key(text)

    def _store_key(self, text: str):
        try:
            pid, where = keys.save_key(text, self.pid)
        except (ValueError, OSError) as exc:
            self.say(f"Could not save the key: {exc}", 6000)
            return
        if pid != self.pid and pid in PROVIDERS:               # key clearly belongs to another provider: switch to it
            self.pid = pid
            from teto_core import storage
            storage.save_settings(moogle_provider=pid)
        self.say(f"Saved the {PROVIDERS[pid].name} key. {where}", 6000)
