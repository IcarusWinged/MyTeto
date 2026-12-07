"""Saving an API key without opening Settings: used by the right-click menu and by `python main.py --set-key`.
Keys are never printed, logged, or taken from command-line arguments (those end up in shell history)."""
from __future__ import annotations

import getpass
import sys

from teto_core import storage
from teto_core.providers import PROVIDERS


def detect_provider(key: str, default: str) -> str:
    """The provider this key clearly belongs to (longest matching key prefix wins), else `default`.

    Generic prefixes such as "sk-" are shared by many services, so when the current provider is a
    custom endpoint (no known prefix) a short generic match never overrides it."""
    key = key.strip()
    best, best_len = default, 0
    for pid, p in PROVIDERS.items():
        for pref in p.key_prefixes:
            if key.startswith(pref) and (len(pref) > best_len or (len(pref) == best_len and pid == default)):
                best, best_len = pid, len(pref)
    if best_len < 5 and default in PROVIDERS and not PROVIDERS[default].key_prefixes:
        return default
    return best


def save_key(key: str, default_provider: str, provider_id: str | None = None) -> tuple[str, str]:
    """Validate and store `key`. Returns (provider_id, human-readable storage place). Raises ValueError / OSError."""
    key = storage.validate_key(key)
    pid = provider_id or detect_provider(key, default_provider)
    if pid not in PROVIDERS:
        raise ValueError(f"unknown provider '{pid}' (choose one of: {', '.join(PROVIDERS)})")
    storage.set_key(PROVIDERS[pid], key)
    return pid, storage.backend_info()[0]


def cli(argv: list[str]) -> int:
    """python main.py --set-key [provider]   (prompts for the key, hidden)   |   --clear-key [provider]"""
    settings = storage.load_settings()
    default = settings.get("moogle_provider") or next(iter(PROVIDERS))
    clear = "--clear-key" in argv
    flag = "--clear-key" if clear else "--set-key"
    i = argv.index(flag)
    pid = argv[i + 1] if len(argv) > i + 1 and not argv[i + 1].startswith("--") else None
    if pid and pid not in PROVIDERS:
        print(f"unknown provider '{pid}'. Choose one of: {', '.join(PROVIDERS)}")
        return 2
    try:
        if clear:
            storage.set_key(PROVIDERS[pid or default], "")
            print(f"Removed the {PROVIDERS[pid or default].name} key.")
            return 0
        key = getpass.getpass("Paste your API key (hidden, then Enter): ") if sys.stdin.isatty() else sys.stdin.readline()
        used, where = save_key(key, default, pid)
        print(f"Saved the {PROVIDERS[used].name} key ({where}). Start Teto with: python main.py")
        return 0
    except (ValueError, OSError) as exc:
        print(f"Could not save the key: {exc}")
        return 1
