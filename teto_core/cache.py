"""Disk cache hygiene: everything the app may regenerate lives in <user dir>/cache and is safe to delete.

Never touched: settings.json, keys, chat.txt. The 3D web view runs off-the-record (RAM only, capped), so this folder
normally stays empty; clear() / trim() are the safety net for stray Chromium or temp files.
    python main.py --cache-info     python main.py --clear-cache
"""
from __future__ import annotations

import shutil

from teto_core import storage

LIMIT_MB = 32          # trim() empties the cache folder when it grows past this
MAX_HISTORY_ITEMS = 200  # chat turns kept in memory


def cache_dir():
    d = storage.user_dir() / "cache"
    d.mkdir(parents=True, exist_ok=True)
    return d


def usage() -> int:
    """Bytes currently used by the cache folder (plus stray *.tmp files in the user dir)."""
    total = sum(p.stat().st_size for p in cache_dir().rglob("*") if p.is_file())
    return total + sum(p.stat().st_size for p in storage.user_dir().glob("*.tmp") if p.is_file())


def clear() -> int:
    """Delete all cached / unusable data. Returns the bytes freed."""
    freed = usage()
    shutil.rmtree(cache_dir(), ignore_errors=True)
    cache_dir()
    for p in storage.user_dir().glob("*.tmp"):
        try:
            p.unlink()
        except OSError:
            pass
    return freed


def trim(limit_mb: float = LIMIT_MB) -> bool:
    """Clear the cache if it is over the limit. True if it was cleared."""
    if usage() > limit_mb * 1024 * 1024:
        clear()
        return True
    return False


def cli(argv) -> int:
    if "--clear-cache" in argv:
        print(f"Cleared {clear() / 1024 / 1024:.1f} MB of cache.")
    else:
        print(f"Cache: {usage() / 1024 / 1024:.1f} MB in {cache_dir()}")
    return 0
