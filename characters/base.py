"""The Character type: everything that makes one character different from another lives in an instance of this."""
from __future__ import annotations

from dataclasses import dataclass, field
import re
from pathlib import Path


@dataclass(frozen=True)
class Reaction:
    """A trigger phrase answered on the spot with a canned line + animation chain (no API call, works offline)."""
    pattern: str                       # regex, matched case-insensitively against the user's message
    lines: tuple                       # replies; {name} = the user's name
    anims: tuple = ("talk",)           # played in order: all but the last once, the last one loops
    seconds: float = 7.0               # back to idle after this long

    def matches(self, text: str) -> bool:
        return re.search(self.pattern, text, re.I) is not None


@dataclass(frozen=True)
class Character:
    id: str
    label: str                         # "Name (tagline)" - the part before " (" is the display name
    folder: Path                       # the character's own folder 
    personas: dict                     # "tiny" / "short" / "full" system prompts ({name} = the user's name)
    lines: dict                        # canned bubble lines: placeholder, hello, need_key, busy, stopped, fresh, coding, code
    aliases: dict = field(default_factory=dict)   # logical animation name -> this character's real animation name
    idle_moves: tuple = ()             # random idle animations (empty: the default blink / wave behaviour)
    done_moves: tuple = ()             # played after an answer (empty: "happy")
    fail_moves: tuple = ()             # played after an error (empty: "idle")
    talk_moves: tuple = ("talk",)      # animations played while an answer streams in (one is picked per answer)
    menu_anims: tuple = ()             # animations listed in the right-click menu (empty: all of them)
    reactions: tuple = ()              # Reaction(...) rules answered locally, before anything is sent to the model
    says_kupo: bool = False            # only characters that talk like that may keep the word in answers
    model: Path | None = None          # the .vrm file the 3D avatar loads

    @property
    def name(self) -> str:
        return self.label.split(" (")[0]

    def persona(self, mode: str, user_name: str) -> str:
        return self.personas[mode].format(name=user_name)
