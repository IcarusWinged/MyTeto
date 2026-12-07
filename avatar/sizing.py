"""Keep the avatar small on small screens (no Qt)."""
from __future__ import annotations

MAX_SCREEN_FRACTION = 0.42      # the avatar is never taller than this share of the usable screen height


def fit(frame_w: int, frame_h: int, scale: float, screen_h: int) -> tuple[int, int]:
    """Pixel size for a (frame_w x frame_h) avatar at `scale`, capped so a 768 px laptop never gets a giant avatar."""
    w, h = frame_w * scale, frame_h * scale
    limit = max(120, screen_h * MAX_SCREEN_FRACTION)
    if h > limit:
        w, h = w * limit / h, limit
    return max(1, round(w)), max(1, round(h))
