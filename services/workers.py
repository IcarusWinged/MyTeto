"""Background workers (streaming answers, model lists) that connect the widget to the API core (teto_core/)."""
from __future__ import annotations

import asyncio
import dataclasses
import re
import threading

from PySide6.QtCore import QObject, Signal

from teto_core import client, connectors
from teto_core.providers import PROVIDERS, Provider

DEFAULT_CUSTOM_URL = "http://localhost:11434/v1"
MAX_HISTORY = 6  # short context = smaller prompt = faster first token

def provider_for(pid: str, custom_url: str = DEFAULT_CUSTOM_URL) -> Provider:
    p = PROVIDERS[pid]
    if pid == "custom":
        url = custom_url.strip().rstrip("/") or DEFAULT_CUSTOM_URL
        p = dataclasses.replace(p, base_url=url, models_url=url + "/models")
    return p


def tiny(text: str, limit: int = 150) -> str:
    """Collapse whitespace and cut at a word boundary so bubbles stay small."""
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0] or text[:limit]
    return cut.rstrip(",;: ") + "…"


class AsyncRunner:
    """One long-lived asyncio loop on a background thread, so the HTTPS connection stays warm between replies."""

    def __init__(self):
        self.loop = asyncio.new_event_loop()
        threading.Thread(target=self._run, daemon=True, name="moogle-async").start()

    def _run(self):
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    def submit(self, coro):
        return asyncio.run_coroutine_threadsafe(coro, self.loop)


RUNNER = AsyncRunner()


def warm_up(provider: Provider) -> None:
    """Open the TLS connection ahead of the first question (best effort, errors ignored)."""
    if provider.id == "google":
        return

    async def go():
        try:
            async with client._http() as http:
                await http.get(provider.base_url, timeout=6)
        except Exception:
            pass

    RUNNER.submit(go())


class StreamWorker(QObject):
    chunk = Signal(str)
    done = Signal()
    failed = Signal(str)
    ended = Signal()

    def __init__(self, provider, key, model, messages, max_tokens, parent=None):
        super().__init__(parent)
        self.provider, self.key, self.model = provider, key, model
        self.messages, self.max_tokens = messages, max_tokens
        self._stop = False
        self.fut = None

    def start(self):
        self.fut = RUNNER.submit(self._go())

    def stop(self):
        self._stop = True
        if self.fut:
            self.fut.cancel()

    async def _go(self):
        try:
            agen = client.stream_chat(self.provider, self.key, self.model, self.messages, self.max_tokens)
            try:
                async for piece in agen:
                    if self._stop:
                        return
                    self.chunk.emit(piece)
            finally:
                await agen.aclose()
            if not self._stop:
                self.done.emit()
        except asyncio.CancelledError:
            pass
        except Exception as exc:  # APIError, httpx errors, SDK errors ...
            if not self._stop:
                self.failed.emit(client.redact(str(exc) or type(exc).__name__, self.key)[:200])
        finally:
            self.ended.emit()


class ModelsWorker(QObject):
    models = Signal(list)  # [(id, free_or_None)]
    failed = Signal(str)

    def __init__(self, provider, key, parent=None):
        super().__init__(parent)
        self.provider, self.key = provider, key

    def start(self):
        RUNNER.submit(self._go())

    async def _go(self):
        try:
            items = await connectors.get(self.provider).list_models(self.provider, self.key)
            self.models.emit([(m.id, m.free) for m in items])
        except Exception as exc:
            self.failed.emit(client.redact(str(exc) or type(exc).__name__, self.key)[:200])
