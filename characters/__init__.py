"""Character registry. MyTeto ships one character: Kasane Teto, drawn as a 3D VRM avatar (see avatar/)."""
from __future__ import annotations

from characters.base import Character
from characters.teto import CHARACTER as _TETO

CHARACTERS: dict[str, Character] = {_TETO.id: _TETO}
DEFAULT_CHARACTER = _TETO.id


def get(cid: str) -> Character:
    return CHARACTERS.get(cid) or CHARACTERS[DEFAULT_CHARACTER]


def load_sheet(character: Character):
    """The character's animation sheet (imports the Qt side lazily so this package stays light)."""
    from ui.vrm_sprites import VrmSheet

    return VrmSheet(character.model, aliases=character.aliases)


def load(cid: str | None = None):
    """(character, sheet)."""
    ch = get(cid or DEFAULT_CHARACTER)
    return ch, load_sheet(ch)
