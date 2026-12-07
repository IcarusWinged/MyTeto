"""Emotion tags: the persona prompt makes the model start each answer with [joy] / [angry] / ... .

split() pulls the tag off a (partially streamed) answer; guess() is the fallback when a small model forgets it.
Pure Python, no Qt.
"""
from __future__ import annotations

import re

EMOTIONS = ("neutral", "joy", "fun", "angry", "sorrow", "surprised")
_TAG = re.compile(r"^\s*\[([A-Za-z]{3,10})\]\s*")
_ANY_TAG = re.compile(r"^\s*\[[^\]\n]{1,12}\]\s*")


def split(raw: str) -> tuple[str | None, str]:
    """(emotion or None, text without the tag). While a tag may still be arriving, the text is empty."""
    m = _TAG.match(raw)
    if m and m.group(1).lower() in EMOTIONS:
        return m.group(1).lower(), raw[m.end():]
    if raw.lstrip().startswith("[") and "]" not in raw and len(raw) < 14:
        return None, ""                                  # "[jo" ... wait for the rest
    m = _ANY_TAG.match(raw)
    if m:                                                # an invented tag such as [giggle]: drop it, keep the text
        return None, raw[m.end():]
    return None, raw


_RULES = (
    ("angry", re.compile(r"\b(grr+|angry|furious|how dare|annoy\w*)\b", re.I)),
    ("sorrow", re.compile(r"\b(sorry|sad|unfortunately|can't|cannot|apolog\w*)\b", re.I)),
    ("surprised", re.compile(r"\b(wow|whoa|really\?|no way|surpris\w*)\b", re.I)),
    ("joy", re.compile(r"(!|\b(haha|great|love|yay|awesome|glad|nice)\b|:\))", re.I)),
)


def guess(text: str) -> str:
    """Keyword sentiment, used only when the model sent no tag."""
    for emotion, rx in _RULES:
        if rx.search(text):
            return emotion
    return "neutral"
