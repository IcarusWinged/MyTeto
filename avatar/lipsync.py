"""Text -> mouth shape. Pure Python so it can be tested without Qt."""
from __future__ import annotations

VOWELS = "aiueo"


def vowel_of(text: str) -> str | None:
    """The last vowel letter in `text` (a/i/u/e/o), or None. Used per streamed chunk to open the mouth."""
    for ch in reversed(text.lower()):
        if ch in VOWELS:
            return ch
    return None


def strength_of(text: str) -> float:
    """Longer chunks open the mouth a bit wider (0.5 .. 1.0)."""
    return min(1.0, 0.5 + 0.05 * len(text.strip()))
