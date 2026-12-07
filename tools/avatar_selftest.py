"""Offline checks for the avatar's non-Qt parts:  python tools/avatar_selftest.py"""
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from avatar.lipsync import strength_of, vowel_of  # noqa: E402
from avatar.server import AssetServer  # noqa: E402


def check(cond, label):
    print(("ok   " if cond else "FAIL ") + label)
    if not cond:
        check.failed = True


check.failed = False


def get(url, host=None):
    req = urllib.request.Request(url, headers={"Host": host} if host else {})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""


# lipsync
check(vowel_of("Kasane") == "e", "vowel_of picks last vowel")
check(vowel_of("rhythm") is None, "vowel_of None without vowels")
check(0.5 <= strength_of("") <= strength_of("hello world") <= 1.0, "strength_of bounded and growing")

# server
with tempfile.TemporaryDirectory() as d:
    web, models, secret = Path(d, "web"), Path(d, "models"), Path(d, "secret.txt")
    web.mkdir(); models.mkdir()
    (web / "index.html").write_text("hi")
    (models / "a.vrm").write_bytes(b"VRM")
    secret.write_text("nope")
    srv = AssetServer({"/models/": models, "/": web})
    base = srv.start()
    try:
        check(get(base + "/") == (200, b"hi"), "serves index.html at /")
        check(get(base + "/models/a.vrm") == (200, b"VRM"), "serves model route")
        check(get(base + "/models/missing.vrm")[0] == 404, "404 on missing file")
        check(get(base + "/../secret.txt")[0] == 404, "no traversal with ..")
        check(get(base + "/models/..%2fsecret.txt")[0] == 404, "no traversal with encoded slash")
        check(get(base + "/", host="evil.example")[0] == 403, "foreign Host header refused (DNS rebinding)")
        req = urllib.request.Request(base + "/", method="POST", data=b"x")
        try:
            urllib.request.urlopen(req, timeout=5)
            check(False, "POST refused")
        except urllib.error.HTTPError as e:
            check(e.code in (501, 405), "POST refused")
    finally:
        srv.stop()

sys.exit(1 if check.failed else 0)
