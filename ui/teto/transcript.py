"""chat.txt: the running transcript, saving it and opening the file."""
from __future__ import annotations

import datetime
import os
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices

from teto_core import storage


class TranscriptMixin:
    @property
    def chat_file(self) -> Path:
        return storage.user_dir() / "chat.txt"

    def _log(self, who: str, text: str):
        label = self.name if who == "user" else self.ch.name
        self.transcript.append((datetime.datetime.now().strftime("%H:%M:%S"), label, text))
        if self.autosave_chat and who == "assistant":
            self.save_chat(clear=False, announce=False)

    def save_chat(self, clear: bool = False, announce: bool = True):
        """Append the conversation so far to chat.txt (private file); optionally clear the chat afterwards."""
        if not self.transcript:
            if announce:
                self.say("Nothing to save yet.", 1800)
            return
        head = f"=== {datetime.datetime.now():%Y-%m-%d %H:%M} · {self.ch.name} ===\n"
        body = "".join(f"[{t}] {who}: {text}\n" for t, who, text in self.transcript)
        try:
            fd = os.open(self.chat_file, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
            with os.fdopen(fd, "a", encoding="utf-8") as f:
                f.write(head + body + "\n")
        except OSError as exc:
            self.say(f"Could not write chat.txt: {exc}"[:120], 5000)
            return
        if announce:
            self.say("Saved to chat.txt", 2000)
        if clear:
            self.new_chat()
        elif not announce:
            self.transcript.clear()      # autosave writes each exchange once

    def _set_autosave(self, on: bool, announce: bool = True):
        if on == self.autosave_chat:
            return
        self.autosave_chat = on
        storage.save_settings(moogle_autosave_chat=on)
        if announce:
            self.say("Auto-saving to chat.txt" if on else "Auto-save off", 1800)

    def open_chat_file(self):
        if not self.chat_file.exists():
            self.say("No chat.txt yet. Use Save chat first.", 2500)
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.chat_file)))
