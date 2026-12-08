"""Sending a question, streaming the answer into the bubble / chat box, stopping and clearing."""
from __future__ import annotations

import random
import time
import re

from PySide6.QtCore import QTimer

from teto_core import storage
from teto_core.providers import PROVIDERS
from services import emotion
from teto_core import cache
from services.workers import MAX_HISTORY, StreamWorker
from ui.chat.render import has_code, shorten, strip_markdown, wants_code
from ui.teto.constants import BUBBLE_MS, BUBBLE_REFRESH_S, NO_ANSWER_MS


_FILLER_SYMBOLS = "#@£&%$!*~^"


def filler() -> str:
    """A random burst of 3-7 distinct symbols, never the same twice in a row ('%$#!@*', '&^~£#')."""
    return "".join(random.sample(_FILLER_SYMBOLS, random.randint(3, 7)))


class ConversationMixin:
    def _enter(self):
        text = self.mini_input.text().strip()
        if text and self.submit(text):
            self.mini_input.clear()

    def _notice(self, text: str, ms: int = 5000):
        self.say(text, ms)
        if self.chat_window and self.chat_window.isVisible():
            self.chat_window.note(text)

    def submit(self, text: str, chat: bool = False) -> bool:
        if self.worker:
            self._notice(self.ch.lines["busy"], 1500)
            return False
        if storage.looks_like_key(text, PROVIDERS.values()):
            self._notice("That looks like an API key - not sent! Put it in ⚙ Settings.", 6000)
            return True
        if self._react(text):
            return True
        key, model = self._key(), self.models.get(self.pid)
        if not key or not model:
            self._notice("Open ⚙ Settings to set your API key and model.", 5000)
            return False

        self.wake()
        self.history.append({"role": "user", "content": text})
        self._log("user", text)
        self.code_question = wants_code(text)
        self.chat_mode = chat or self.code_question    # chat-box questions are shown in the chat box
        self.code_pending = False
        self.messages.append((self.name, text, True))
        if self.chat_window and self.chat_window.isVisible():
            self.chat_window.add(self.name, text, True)
            self.chat_window.set_busy(True)
        mode = "full" if self.code_question else ("short" if (self.expanded or self.chat_mode) else "tiny")   # only code gets long answers
        system = self.ch.persona(mode, self.name)
        messages = [{"role": "system", "content": system}] + self.history[-MAX_HISTORY:]
        self.reply, self.raw_reply, self.emotion_seen, self._derived_reply = "", "", None, ""
        self._last_bubble = 0.0
        self.speaker.stop()
        self.say(self.ch.lines["coding"] if wants_code(text) else "…", 0)
        self.play("think", "think")
        tokens = 900 if self.code_question else (90 if (self.expanded or self.chat_mode) else 60)
        w = self.worker = StreamWorker(self.provider(), key, model, messages, tokens, self)
        w.chunk.connect(self._on_chunk)
        w.done.connect(self._on_done)
        w.failed.connect(self._on_failed)
        w.ended.connect(lambda w=w: self._worker_gone(w))
        w.ended.connect(w.deleteLater)
        self.watchdog.start(NO_ANSWER_MS)
        w.start()
        return True

    def _react(self, text: str) -> bool:
        """Canned in-character answers (e.g. Aya and "love you"): shown like a normal answer, nothing is sent to the model."""
        rule = next((r for r in self.ch.reactions if r.matches(text)), None)
        if rule is None:
            return False
        reply = random.choice(rule.lines).format(name=self.name)
        self.wake()
        self.history.append({"role": "user", "content": text})
        self.history.append({"role": "assistant", "content": reply})
        self._log("user", text)
        self._log("assistant", reply)
        self.messages.append((self.name, text, True))
        self.messages.append((self.char_name, reply, False))
        if self.chat_window and self.chat_window.isVisible():
            self.chat_window.add(self.name, text, True)
            self.chat_window.add(self.char_name, reply, False)
        self.say(strip_markdown(reply), 9000)
        self.play(rule.anims[0], rule.anims[1:] or rule.anims[0])
        QTimer.singleShot(int(rule.seconds * 1000), lambda: self.state in rule.anims and not self.worker and self.play("idle"))
        return True

    _last_bubble = 0.0

    def _on_chunk(self, piece):
        self.watchdog.start(NO_ANSWER_MS)
        if not self.reply and not self.raw_reply:
            talk = random.choice(self.ch.talk_moves)
            self.play(talk, talk)
        if self.reply != self._derived_reply:
            self.raw_reply = self.reply                       # reply was set from outside (tests, restored state)
        self.raw_reply += piece
        tag, text = emotion.split(self.raw_reply)             # "[joy] Hi!" -> ("joy", "Hi!"); the tag is never shown
        self.reply = self._derived_reply = self._finish_text(text)
        if tag and tag != self.emotion_seen:
            self.emotion_seen = tag
            if hasattr(self.sprite, "set_emotion"):
                self.sprite.set_emotion(tag)
        if hasattr(self.sprite, "pulse_text"):
            self.sprite.pulse_text(piece)                     # mouth follows the streaming text
        if has_code(self.reply):
            self.chat_mode = True                     # code never goes into the tiny bubble
        if self.chat_window and self.chat_window.isVisible():
            self.chat_window.stream(self.reply)
        now = time.monotonic()
        if now - self._last_bubble < BUBBLE_REFRESH_S and self.reply:      # at most ~12 bubble updates a second; _on_done shows the final text
            return
        self._last_bubble = now
        if self.chat_mode:
            self.say(self.ch.lines["coding"], 0)
        else:
            self.say(strip_markdown(self.reply), 0)

    def _on_done(self):
        self.watchdog.stop()
        tag, text = emotion.split(self.raw_reply)
        reply = self._finish_text(text or self.reply).strip() or "…"
        if tag is None and hasattr(self.sprite, "set_emotion"):    # the model forgot the tag: guess from the words
            self.sprite.set_emotion(emotion.guess(reply))
        if not has_code(reply):
            self.speaker.speak(re.sub(r"[#@£&%$!*~^]{3,}", "", strip_markdown(reply)))   # fillers are not read aloud              # no-op unless voice is turned on in Settings
        self.history.append({"role": "assistant", "content": reply})
        del self.history[:-cache.MAX_HISTORY_ITEMS]            # bounded memory in very long sessions
        del self.messages[:-cache.MAX_HISTORY_ITEMS]
        self._log("assistant", reply)
        self.messages.append((self.char_name, reply, False))
        if self.chat_window and self.chat_window.isVisible():
            self.chat_window.finish(reply)
            self.chat_window.set_busy(False)
        if has_code(reply):                           # never show code in the tiny bubble: ask to open the chat box
            self.code_pending = True
            self.say(self.ch.lines["code"], 15000)
        else:
            self.say(strip_markdown(reply) or "…", BUBBLE_MS)
        self._finish_talking(len(reply))

    def _finish_talking(self, chars: int):
        """She keeps talking while the answer is on screen (about 45 ms per character, 1.2-8 s), then plays her "done" move.
        A fast answer used to cut the talking animation after a split second."""
        if not self.state.startswith("talk"):
            talk = random.choice(self.ch.talk_moves)      # e.g. the answer came in one piece: no chunk started her talking
            self.play(talk, talk)
        QTimer.singleShot(max(1200, min(8000, chars * 45)), self._end_talking)

    def _end_talking(self):
        if self.state.startswith("talk") and not self.worker and not self.dragging:    # a newer question / reaction wins
            self.play(random.choice(self.ch.done_moves) if self.ch.done_moves else "happy")

    def _on_failed(self, msg):
        self.watchdog.stop()
        if self.chat_window:
            self.chat_window.abort()
            self.chat_window.set_busy(False)
            if self.chat_window.isVisible():
                self.chat_window.note(msg)
        if self.messages and self.messages[-1][2]:
            self.messages.pop()
            if self.chat_window and self.chat_window.isVisible():
                self.chat_window.rebuild()
        if self.history and self.history[-1]["role"] == "user":
            self.history.pop()
            if self.transcript and self.transcript[-1][1] == self.name:
                self.transcript.pop()
        self.say(msg, 8000)
        self.play(random.choice(self.ch.fail_moves) if self.ch.fail_moves else "idle")

    def _worker_gone(self, worker):
        if self.worker is worker:        # a stopped worker must not clear the newer one
            self.worker = None

    def _finish_text(self, text: str) -> str:
        """Clean an answer: no kupo for other characters, and anything that is not code stays short (2 sentences)."""
        text = self._no_swearing(self._no_kupo(text))
        if self.code_question or has_code(text):
            return text
        return shorten(text)

    _SWEARS = re.compile(r"\b(fuck\w*|fck\w*|shit\w*|bitch\w*|bastard\w*|asshole\w*|damn\w*|crap\w*|dick\w*|piss\w*)\b", re.I)

    def _no_swearing(self, text: str) -> str:
        """Frustration fillers are random symbol bursts; a model that writes a real swear word anyway gets one instead."""
        return self._SWEARS.sub(lambda _m: filler(), text)

    def _no_kupo(self, text: str) -> str:
        """Only characters with says_kupo keep it: strip it from every other character's answers, whatever the model does."""
        if self.ch.says_kupo:
            return text
        return re.sub(r"\b[Kk]upo\b[!,.…]*[ \t]*", "", text)

    def _timed_out(self):
        if self.worker:
            self.worker.stop()
            self.worker = None
            self._on_failed("No answer - the model took too long. Try again.")

    def stop_reply(self):
        self.watchdog.stop()
        self.speaker.stop()
        if self.worker:
            self.worker.stop()
            self.worker = None           # free the box right away: the next message works immediately
            if self.chat_window:
                self.chat_window.abort()
                self.chat_window.set_busy(False)
            if self.messages and self.messages[-1][2]:
                self.messages.pop()
                if self.chat_window and self.chat_window.isVisible():
                    self.chat_window.rebuild()
            if self.history and self.history[-1]["role"] == "user":
                self.history.pop()
                if self.transcript and self.transcript[-1][1] == "user":
                    self.transcript.pop()
            self.say(self.ch.lines["stopped"], 1500)
            self.play("idle")

    def new_chat(self):
        """Clear the chat: stop any answer, forget the conversation, empty the box and the bubble."""
        self.stop_reply()
        self.history.clear()
        self.transcript.clear()
        self.messages.clear()
        self.code_pending = False
        if self.chat_window:
            self.chat_window.rebuild()
        self.reply = ""
        self.mini_input.clear()
        self.bubble_timer.stop()
        self.say(self.ch.lines["fresh"], 2000)
        self.play("idle")
