"""A tiny static-file server bound to 127.0.0.1 only.

ES modules and fetch() do not work from file://, so the page and the model are served over http.
Only the folders you register are reachable, only GET/HEAD, no directory listings, and requests
whose Host header is not the loopback address are refused (blocks DNS-rebinding from web pages).
"""
from __future__ import annotations

import mimetypes
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("model/gltf-binary", ".vrm")


class AssetServer:
    """routes: URL prefix -> folder, e.g. {"/models/": MODELS_DIR, "/": WEB_DIR} (longest prefix wins)."""

    def __init__(self, routes: dict[str, Path]):
        self.routes = sorted(((p, Path(d).resolve()) for p, d in routes.items()), key=lambda r: -len(r[0]))
        self._httpd: ThreadingHTTPServer | None = None
        self.port = 0

    def resolve(self, url_path: str) -> Path | None:
        """Map a URL path to a file inside a registered folder, or None."""
        path = unquote(urlsplit(url_path).path)
        for prefix, folder in self.routes:
            if path.startswith(prefix):
                rel = path[len(prefix):] or "index.html"
                target = (folder / rel).resolve()
                if target.is_file() and target.is_relative_to(folder):
                    return target
                return None
        return None

    def start(self) -> str:
        server = self

        class Handler(BaseHTTPRequestHandler):
            def _send(self, head_only: bool):
                host = (self.headers.get("Host") or "").split(":")[0]
                if host not in ("127.0.0.1", "localhost"):
                    return self.send_error(403)
                target = server.resolve(self.path)
                if target is None:
                    return self.send_error(404)
                data = target.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", mimetypes.guess_type(target.name)[0] or "application/octet-stream")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                if not head_only:
                    self.wfile.write(data)

            def do_GET(self):
                self._send(False)

            def do_HEAD(self):
                self._send(True)

            def log_message(self, *args):  # keep the console quiet
                pass

        self._httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self._httpd.server_address[1]
        threading.Thread(target=self._httpd.serve_forever, daemon=True, name="avatar-http").start()
        return f"http://127.0.0.1:{self.port}"

    def stop(self) -> None:
        if self._httpd:
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None
