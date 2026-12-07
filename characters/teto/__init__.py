"""Kasane Teto, the one character. Model: models/teto.vrm ("Kasane_teto", VRM 1.0, by AvgAtBest): redistribution and
modification allowed, credit not required, personal non-profit use only. Drawn by the web view (PySide6-WebEngine)."""
from pathlib import Path

from characters.base import Character, Reaction
from characters.teto import persona

MODEL = Path(__file__).resolve().parents[2] / "models" / "teto.vrm"


CHARACTER = Character(
    id="teto",
    label="Teto (drill-hair singer)",
    folder=Path(__file__).resolve().parent,
    personas={"tiny": persona.TINY, "short": persona.SHORT, "full": persona.FULL},
    lines=persona.LINES,
    model=MODEL,
    idle_moves=("blink", "blink", "wave"),
    done_moves=("happy",),
    fail_moves=("sad", "shock"),
    talk_moves=("talk", "talk", "talk_smile"),
    menu_anims=("idle", "blink", "wave", "happy", "talk", "talk_smile", "talk_angry", "talk_sad", "think", "sleep",
                "sad", "shock", "blush", "curse"),
    reactions=(Reaction(persona.BRAIN_PATTERN, persona.BRAIN_LINES, anims=("shock", "happy"), seconds=6),
               Reaction(persona.BREAD_PATTERN, persona.BREAD_LINES, anims=("happy",), seconds=5),),
)
