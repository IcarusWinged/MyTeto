"""Call prepare() once, at the very top of main.py, BEFORE QApplication exists.

QtWebEngine must be imported before the application object is created, and the Chromium flags must be set
before that too. Returns False (and the VRM character is simply not offered) when PySide6-WebEngine is missing.
"""
from __future__ import annotations

import importlib


def prepare() -> bool:
    try:
        from avatar import chromium

        chromium.apply()
        importlib.import_module("PySide6.QtWebEngineWidgets")
        return True
    except ImportError:
        return False
