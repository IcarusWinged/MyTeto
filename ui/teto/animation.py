"""Sprite animation: play, tick, idle behaviour, sleep/wake."""
from __future__ import annotations

import random

from ui.teto.constants import DRAG_ANIMS, SLEEP_AFTER_MS


class AnimationMixin:
    def play(self, name, then="idle"):
        real = self.sheet.resolve(name)
        info = self.sheet.anims[real]
        self.state = name
        self.sprite.anim, self.sprite.index, self.then = real, 0, then
        self.timer.start(int(1000 / info["fps"]))
        self.sprite.update()

    def _tick(self):
        info = self.sheet.anims[self.sprite.anim]
        self.sprite.index += 1
        if self.sprite.index >= info["frames"]:
            if info["loop"]:
                self.sprite.index = 0
            else:
                nxt = self.then                  # a name, or a chain of names: play them one after the other
                if isinstance(nxt, (tuple, list)):
                    head, tail = nxt[0], tuple(nxt[1:])
                    self.play(head, tail[0] if len(tail) == 1 else (tail or head))
                else:
                    self.play(nxt, nxt)
                return
        self.sprite.update()

    def _random_behavior(self):
        if (self.state in ("sleep", "happy", "think", "fly", "curse", "blush", *DRAG_ANIMS)
                or self.state.startswith("talk") or self.worker or self.dragging):
            return
        roll = random.random()
        if self.ch.idle_moves:
            if roll < 0.35:
                self.play(random.choice(self.ch.idle_moves))
            return
        if roll < 0.5:
            self.play("blink")
        elif roll < 0.65:
            self.play("wave")

    def wake(self):
        self.sleep_timer.start(SLEEP_AFTER_MS)
        if self.state == "sleep":
            self.play("happy")
