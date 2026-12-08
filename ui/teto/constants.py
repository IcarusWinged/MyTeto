"""Timing and size constants for Teto widget."""
NO_ANSWER_MS = 30_000          # give up when the model sends nothing for this long (never stay stuck on "…")
DRAG_ANIMS = ("drag_left", "drag_right", "drag_hold")
SLEEP_AFTER_MS = 90_000
BUBBLE_MS = 25_000
BUBBLE_REFRESH_S = 0.08      # while an answer streams, redraw the bubble at most this often
COMPACT_W, EXPANDED_W = 190, 300
CORNER_BTN = 20                # side of the little corner buttons (expand / settings / theme), px
