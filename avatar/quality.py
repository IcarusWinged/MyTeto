"""Avatar quality presets (no Qt). Default is 'low' (level 4). 'auto' adapts to the frame rate; the others pin a level of
avatar/web/js/config.js -> quality.levels (0 = best ... 4 = lowest)."""
from __future__ import annotations

PRESETS = {"auto": "auto", "high": "0", "medium": "2", "low": "4"}
LABELS = {"auto": "Auto (adapts to your PC)", "high": "High (best looking)", "medium": "Medium", "low": "Low (fastest, default)"}
DEFAULT = "low"                 # starts at the lowest resolution; switch to auto/high/medium from the menu or Settings


def normalize(mode: str | None) -> str:
    """Any user input -> one of PRESETS' keys (unknown values become 'auto')."""
    m = str(mode or DEFAULT).strip().lower()
    return m if m in PRESETS else DEFAULT


def js_value(mode: str | None) -> str:
    """What the page's ?quality= parameter / setQualityMode() understands."""
    return PRESETS[normalize(mode)]
