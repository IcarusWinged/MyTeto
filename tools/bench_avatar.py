"""Frame-rate benchmark of the avatar page in headless Chromium (software WebGL unless a GPU exists).

    pip install playwright && playwright install chromium
    python tools/bench_avatar.py [--min-fps 30]

Prints fps per fixed quality level (0 = best) and then lets the adaptive controller run, reporting where it ends up.
In GitHub Actions the table is appended to the job summary. CI runners have no GPU, so absolute numbers are a
worst case; the useful signal is how much each level helps and that adaptive mode converges.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from playwright.sync_api import sync_playwright  # noqa: E402

from avatar import config  # noqa: E402
from avatar.server import AssetServer  # noqa: E402

ARGS = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--no-sandbox"]


def open_page(browser, base, query):
    page = browser.new_page(viewport={"width": 380, "height": 440})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"{base}/index.html?model=/models/{config.find_model().name}&debug=1{query}")
    page.wait_for_function("window.avatar !== undefined", timeout=120_000)
    return page, errors


def sample(page, seconds):
    """Average of the page's own once-per-second fps counter."""
    vals = []
    for _ in range(seconds):
        page.wait_for_timeout(1000)
        vals.append(page.evaluate("window.avatar.info().fps"))
    return sum(vals) / len(vals)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-fps", type=float, default=0, help="exit 1 if the adaptive run ends below this")
    ap.add_argument("--adaptive-seconds", type=int, default=24)
    args = ap.parse_args()

    srv = AssetServer({"/models/": config.MODELS_DIR, "/": config.WEB_DIR})
    base = srv.start()
    rows, adaptive = [], {}
    with sync_playwright() as p:
        browser = p.chromium.launch(args=ARGS)
        for level in range(5):
            page, errors = open_page(browser, base, f"&quality={level}")
            page.wait_for_timeout(3000)                       # warm-up: shader compile + texture upload
            rows.append({"level": level, "fps": round(sample(page, 4), 1), "errors": errors})
            page.close()
        page, errors = open_page(browser, base, "")            # adaptive: starts at level 0 and steps down on its own
        t0, trace = time.time(), []
        while time.time() - t0 < args.adaptive_seconds:
            page.wait_for_timeout(2000)
            info = page.evaluate("window.avatar.info()")
            trace.append((round(time.time() - t0), info["quality"], info["fps"]))
        adaptive = {"final_level": trace[-1][1], "final_fps": trace[-1][2], "trace": trace, "errors": errors}
        browser.close()
    srv.stop()

    lines = ["| quality level | fps |", "|---|---|"] + [f"| {r['level']} | {r['fps']} |" for r in rows]
    lines += ["", f"adaptive: ended at level {adaptive['final_level']} with {adaptive['final_fps']} fps",
              "trace (s, level, fps): " + json.dumps(adaptive["trace"])]
    text = "\n".join(lines)
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write("### Avatar benchmark (software WebGL, no GPU)\n\n" + text + "\n")
    bad = [r for r in rows if r["errors"]] + ([adaptive] if adaptive["errors"] else [])
    if bad:
        print("page errors:", bad)
        return 1
    return 1 if adaptive["final_fps"] < args.min_fps else 0


if __name__ == "__main__":
    sys.exit(main())
