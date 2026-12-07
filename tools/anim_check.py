"""Plays every avatar state in headless Chromium at the real widget size; checks each really moves and reports fps.

    python tools/anim_check.py [--out frames]   (writes a markdown table to $GITHUB_STEP_SUMMARY and one PNG per state)"""
import argparse
import hashlib
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from playwright.sync_api import sync_playwright  # noqa: E402

from avatar import config, sizing  # noqa: E402
from avatar.server import AssetServer  # noqa: E402

ARGS = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--no-sandbox"]
STILL_OK = {"sleep"}                      # may look almost still (closed eyes, slow breathing)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="anim_frames")
    ap.add_argument("--quality", default="4")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(exist_ok=True)
    w, h = sizing.fit(64, 76, 3, 768)
    srv = AssetServer({"/models/": config.MODELS_DIR, "/": config.WEB_DIR})
    base = srv.start()
    rows, errors, bad = [], [], []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=ARGS)
        page = browser.new_page(viewport={"width": w, "height": h})
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(f"{base}/index.html?model=/models/{config.find_model().name}&quality={args.quality}")
        page.wait_for_function("window.avatar !== undefined", timeout=120_000)
        page.wait_for_timeout(3000)
        info = page.evaluate("window.avatar.info()")
        for state in info["emotions"]:
            page.evaluate("(s) => window.avatar.play(s)", state)
            page.wait_for_timeout(600)
            hashes = []
            for i in range(6):
                if state.startswith("talk"):
                    page.evaluate("window.avatar.mouth('aa', %s)" % (0.9 if i % 2 else 0.1))
                page.wait_for_timeout(260)
                png = page.screenshot()
                hashes.append(hashlib.md5(png).hexdigest())
                if i == 3:
                    (out / f"{state}.png").write_bytes(png)
            distinct = len(set(hashes))
            fps = page.evaluate("window.avatar.info().fps")
            rows.append((state, distinct, fps))
            if distinct < 2 and state not in STILL_OK:
                bad.append(state)
        for g in info["gestures"]:
            page.evaluate("(g) => window.avatar.gesture(g)", g)
            page.wait_for_timeout(150)
        final = page.evaluate("window.avatar.info()")
        browser.close()
    srv.stop()
    lines = [f"| state | distinct frames (of 6) | fps |", "|---|---|---|"] + [f"| {s} | {d} | {f} |" for s, d, f in rows]
    text = "\n".join(lines)
    print(text)
    print(f"size {w}x{h}, quality level {args.quality}; gestures played: {', '.join(info['gestures'])}; ends at level {final['quality']}")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(f"### Animation check ({w}x{h}, quality {args.quality}, software WebGL, no GPU)\n\n{text}\n")
    if errors:
        print("FAIL page errors:", errors[:3])
    if bad:
        print("FAIL states that never changed:", bad)
    print("ok   all animations move" if not (errors or bad) else "")
    return 1 if (errors or bad) else 0


if __name__ == "__main__":
    sys.exit(main())
