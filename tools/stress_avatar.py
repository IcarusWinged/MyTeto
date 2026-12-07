"""Stress the avatar page in headless Chromium at the real (small) widget size.

    python tools/stress_avatar.py [--iterations 6000]

Hammers every bridge call (states, emotions, mouth pulses, gestures, look-at, quality switches, spring bones) from
inside the page, then checks: no page errors, still alive and rendering, JS heap growth bounded.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from playwright.sync_api import sync_playwright  # noqa: E402

from avatar import config, sizing  # noqa: E402
from avatar.server import AssetServer  # noqa: E402

ARGS = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--no-sandbox",
        "--enable-precise-memory-info", "--js-flags=--expose-gc"]
STRESS_JS = """
async (n) => {
  const A = window.avatar, pick = (a) => a[Math.floor(Math.random() * a.length)];
  const states = A.info().emotions, gestures = A.info().gestures;
  const emos = ['neutral','joy','fun','angry','sorrow','surprised','nonsense',''];
  const modes = ['auto', 0, 2, 4, 'auto', 'junk'];
  for (let i = 0; i < n; i++) {
    A.play(pick(states)); A.setEmotion(pick(emos), Math.random() * 1.5 - 0.2);
    A.mouth(pick(['a','i','u','e','o','x','']), Math.random() * 2);
    A.gesture(pick(gestures.concat(['nope']))); A.lookAt(Math.random()*4-2, Math.random()*4-2);
    A.setTalking(Math.random() < 0.5);
    if (i % 200 === 0) { A.setQualityMode(pick(modes)); A.setSpringBones(Math.random() < 0.5); }
    if (i % 25 === 0) await new Promise((r) => setTimeout(r, 0));
  }
  return A.info();
}
"""


def heap(page):
    page.evaluate("gc()")
    return page.evaluate("performance.memory.usedJSHeapSize") / 1e6


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--iterations", type=int, default=6000)
    ap.add_argument("--max-heap-growth-mb", type=float, default=60)
    args = ap.parse_args()
    w, h = sizing.fit(64, 76, 3, 768)                     # the real widget size on a 768 px laptop

    srv = AssetServer({"/models/": config.MODELS_DIR, "/": config.WEB_DIR})
    base = srv.start()
    problems = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=ARGS)
        page = browser.new_page(viewport={"width": w, "height": h})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.goto(f"{base}/index.html?model=/models/{config.find_model().name}&quality=auto")
        page.wait_for_function("window.avatar !== undefined", timeout=120_000)
        page.wait_for_timeout(3000)
        before = heap(page)
        info = page.evaluate(STRESS_JS, args.iterations)
        page.wait_for_timeout(3000)
        after = heap(page)
        alive = page.evaluate("window.avatar.info().fps")
        browser.close()
    srv.stop()

    growth = after - before
    print(f"size {w}x{h}  iterations {args.iterations}  heap {before:.1f} -> {after:.1f} MB (+{growth:.1f})  fps now {alive}")
    if errors:
        problems.append(f"page errors: {errors[:3]}")
    if growth > args.max_heap_growth_mb:
        problems.append(f"JS heap grew {growth:.1f} MB")
    if not info or not info.get("expressions"):
        problems.append("avatar.info() broken after stress")
    for pr in problems:
        print("FAIL", pr)
    print("ok   stress passed" if not problems else "")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
