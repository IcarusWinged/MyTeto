"""Chromium switches for Qt WebEngine. Call apply() BEFORE QApplication is created."""
from __future__ import annotations

import os

# --ignore-gpu-blocklist: Chromium often blocklists Intel iGPUs and falls back to slow software WebGL.
DEFAULT_FLAGS = ("--ignore-gpu-blocklist", "--disable-gpu-shader-disk-cache", "--disk-cache-size=1")


def apply(extra: tuple[str, ...] = ()) -> None:
    """Merge our flags into QTWEBENGINE_CHROMIUM_FLAGS (set AVATAR_CHROMIUM_FLAGS to replace them)."""
    flags = os.environ.get("AVATAR_CHROMIUM_FLAGS")
    flags = flags.split() if flags is not None else list(DEFAULT_FLAGS)
    flags += list(extra)
    current = os.environ.get("QTWEBENGINE_CHROMIUM_FLAGS", "").split()
    merged = current + [f for f in flags if f not in current]
    os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = " ".join(merged)
