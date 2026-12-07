"""Mouse handling: drag Teto around (with direction-aware animations), click and hop."""
from __future__ import annotations

from PySide6.QtCore import Qt

from teto_core import storage
from ui.teto.constants import DRAG_ANIMS


class DragMixin:
    def mousePressEvent(self, e):
        self.wake()
        if e.button() == Qt.LeftButton:
            self.drag_offset = e.globalPosition().toPoint() - self.frameGeometry().topLeft()
            self.moved = False
            self.last_x = e.globalPosition().toPoint().x()

    def mouseMoveEvent(self, e):
        if self.drag_offset is not None and e.buttons() & Qt.LeftButton:
            pos = e.globalPosition().toPoint()
            if not self.moved and (pos - (self.frameGeometry().topLeft() + self.drag_offset)).manhattanLength() < 2:
                return
            self.moved = True
            self.move(pos - self.drag_offset)
            self._on_drag_move(pos.x() - self.last_x)
            self.last_x = pos.x()

    def _on_drag_move(self, dx: int):
        """Pick the drag animation from the smoothed horizontal speed (with hysteresis, so it never flickers)."""
        self.dragging = True
        self.vx = 0.6 * self.vx + 0.4 * dx
        if self.vx <= -1.2:
            self._set_drag("left")
        elif self.vx >= 1.2:
            self._set_drag("right")
        elif abs(self.vx) < 0.4 and self.drag_dir not in ("left", "right"):
            self._set_drag("hold")
        self.drag_still.start()  # no movement for 140 ms -> dangle

    def _set_drag(self, direction: str):
        name = f"drag_{direction}"
        if not self.sheet.has(name):
            return
        if direction == "hold":
            self.vx = 0.0
        if self.drag_dir != direction or self.state != name:
            self.drag_dir = direction
            index = self.sprite.index if self.state in DRAG_ANIMS else 0
            self.play(name, name)
            self.sprite.index = min(index, len(self.sheet.frames[self.sprite.anim]) - 1)  # keep the flap going across a turn

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.drag_offset is not None:
            self.drag_offset = None
            self.drag_still.stop()
            was_dragging, self.dragging, self.drag_dir, self.vx = self.dragging, False, "hold", 0.0
            if self.moved:
                p = self.pos()
                storage.save_settings(moogle_pos=[p.x(), p.y()])
                if was_dragging:  # back to whatever he was doing
                    if self.worker:
                        state = "talk" if self.reply else "think"
                        self.play(state, state)
                    else:
                        self.play("happy")
            elif not self.worker:
                self.play("happy")
