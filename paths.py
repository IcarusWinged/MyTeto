"""Single place for every filesystem location the app uses."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"                 # shared assets (not tied to one character)
ICON_DIR = ASSETS / "icons"              # pixel-art icons, made by tools/make_icons.py
FONT_DIR = ASSETS / "fonts"              # bundled pixel fonts (SIL Open Font License)
CHARACTERS_DIR = ROOT / "characters"     # one folder per character, each with its own assets/
