"""3D avatar: a VRM model drawn by three.js inside a Qt web view.

    config.py    paths and constants
    server.py    tiny localhost-only file server (the page needs http://, not file://)
    chromium.py  Chromium flags, must be applied before QApplication exists
    lipsync.py   pure text -> vowel helper (no Qt, unit-testable)
    view.py      AvatarView widget: the only Qt class the rest of the app should touch
    web/         the page itself (see web/js/*)
"""
