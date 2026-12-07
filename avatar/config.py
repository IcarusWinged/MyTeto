"""Paths and constants for the avatar. Nothing here imports Qt."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = Path(__file__).resolve().parent / "web"
MODELS_DIR = ROOT / "models"
DEFAULT_MODEL = "teto.vrm"

LOG_PREFIX = "[avatar] "          # web page console lines that start with this are routed to Python
DEFAULT_SIZE = (380, 440)         # window size: roughly portrait, head and shoulders
WATCHDOG_MS = 5000               # health check interval
WATCHDOG_MISSES = 4               # unanswered checks (20 s) before the page is reloaded
WATCHDOG_MAX_RESTARTS = 2             # each reload keeps ~250 MB in software-WebGL setups, so only a couple
LOOK_POLL_MS = 66                 # how often the cursor position is sent to the page (~15 Hz)

CREDIT = 'Model: "Kasane_teto" (VRM 1.0) by AvgAtBest. Licence: personal non-profit use; credit not required.'


def find_model(name: str | None = None) -> Path:
    """models/<name>, or the first .vrm in models/ when no name is given."""
    if name:
        p = Path(name)
        p = p if p.is_absolute() else MODELS_DIR / name
        if p.is_file():
            return p
        raise FileNotFoundError(f"model not found: {p}")
    default = MODELS_DIR / DEFAULT_MODEL
    if default.is_file():
        return default
    found = sorted(MODELS_DIR.glob("*.vrm"))
    if not found:
        raise FileNotFoundError(f"put a .vrm in {MODELS_DIR}")
    return found[0]
