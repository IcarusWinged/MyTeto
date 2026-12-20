"""Renders docs/demo.gif (silent, plays in the README) + docs/demo.mp4 (with the beat) + docs/preview.png: the real app (offscreen) answering a scripted chat, composited on a desktop.

    QT_QPA_PLATFORM=offscreen python tools/make_demo.py [--quality high]     (needs PySide6-WebEngine, Pillow, ffmpeg)
The chat uses a tiny local server with scripted answers, so no API key or network is needed."""
import argparse, json, os, shutil, subprocess, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

os.environ.update(QT_QPA_PLATFORM="offscreen", PET_ASSISTANT_HOME=tempfile.mkdtemp(), CUSTOM_API_KEY="local")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
ap = argparse.ArgumentParser()
ap.add_argument("--quality", default="high")
args = ap.parse_args()
os.environ["MYTETO_QUALITY"] = args.quality

from avatar import bootstrap  # noqa: E402
assert bootstrap.prepare(), "PySide6-WebEngine is required"
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from PySide6.QtCore import QEventLoop, QTimer  # noqa: E402
from PySide6.QtGui import QImage  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402
from teto_core import storage  # noqa: E402
from version import VERSION  # noqa: E402
from ui.theme import THEMES  # noqa: E402

ANSWERS = {
    "hello": "[joy] Hi {name}! I'm Teto. I live on your desktop and I can chat, answer questions and keep you company.",
    "what can you do": "[fun] I answer questions, write small snippets of code, and react with my face. Big code opens in the chat box.",
}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        last = [m for m in req["messages"] if m["role"] == "user"][-1]["content"].lower()
        text = next((v for k, v in ANSWERS.items() if k in last), "[neutral] Tell me more!").replace("{name}", "friend")
        self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
        for word in text.split(" "):
            self.wfile.write(("data: " + json.dumps({"choices": [{"delta": {"content": word + " "}}]}) + "\n\n").encode())
            self.wfile.flush(); time.sleep(0.12)
        self.wfile.write(b"data: [DONE]\n\n")


srv = ThreadingHTTPServer(("127.0.0.1", 8766), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
storage._keyring = lambda: None
storage.save_settings(moogle_provider="custom", moogle_custom_url="http://127.0.0.1:8766/v1",
                      moogle_models={"custom": "demo"}, moogle_theme="light", moogle_styles={"light": {**THEMES["light"], "font": 15}}, moogle_name="friend")
from ui.teto.widget import TetoWindow  # noqa: E402

qa = QApplication([])
w = TetoWindow(); w.show()
FPS, W, H_ = 10, 960, 540
out = Path(tempfile.mkdtemp()); n = [0]
FONT = ImageFont.load_default(size=52)        # scene title: big
BODY = ImageFont.load_default(size=30)        # scene text: big
SMALL = ImageFont.load_default(size=22)       # taskbar
caption = ["", ""]


def wallpaper() -> Image.Image:
    """Pastel desktop: light pink (top-left) -> light blue (middle) -> light cream yellow (bottom-right)."""
    import numpy as np
    yy, xx = np.mgrid[0:H_, 0:W]
    t = np.clip((xx / W * 0.45 + yy / H_ * 0.55), 0, 1)[..., None]
    pink, blue, cream = (np.array(c, float) for c in ((255, 211, 228), (200, 228, 255), (255, 245, 208)))
    rgb = np.where(t < 0.5, pink + (blue - pink) * (t / 0.5), blue + (cream - blue) * ((t - 0.5) / 0.5))
    bg = Image.fromarray(rgb.astype("uint8"), "RGB"); d = ImageDraw.Draw(bg)
    d.rectangle([0, H_ - 44, W, H_], fill=(255, 250, 244))   # light taskbar
    d.text((18, H_ - 35), f"MyTeto {VERSION}", fill=(120, 100, 140), font=SMALL)
    return bg


BG = wallpaper()
veil = [0.0]                                                 # 0 = scene fully visible, 1 = faded out to the pastel backdrop
_lg = Image.open(ROOT / "docs" / "logo.png").convert("RGBA")
LOGO = _lg.resize((_lg.width // 6 * 8, _lg.height // 6 * 8), Image.NEAREST)   # 54x36 pixel art at exactly 8x: crisp, no blur


def wrap(d, text, font, width):
    """Word-wrap `text` to `width` pixels (explicit newlines are ignored)."""
    lines, cur = [], ""
    for word in " ".join(text.split()).split(" "):
        t = (cur + " " + word).strip()
        if d.textlength(t, font=font) <= width:
            cur = t
        else:
            lines.append(cur); cur = word
    return "\n".join(lines + [cur])


def frame() -> None:
    pm = w.grab().toImage().convertToFormat(QImage.Format.Format_RGBA8888)
    img = Image.frombytes("RGBA", (pm.width(), pm.height()), bytes(pm.constBits())).copy()
    s = (H_ - 44 - 16) / img.height; img = img.resize((int(img.width * s), int(img.height * s)), Image.LANCZOS)   # fill the height
    f = BG.copy(); d = ImageDraw.Draw(f)
    textw = W - img.width - 40 - 70
    d.multiline_text((44, 50), wrap(d, caption[0], FONT, textw), fill=(86, 62, 120), font=FONT, spacing=8)
    d.multiline_text((44, 140), wrap(d, caption[1], BODY, textw), fill=(104, 88, 138), font=BODY, spacing=12)
    f.paste(img, (W - img.width - 40, H_ - 44 - img.height), img)
    if veil[0] > 0:
        f = Image.blend(f, BG, min(1.0, veil[0]))
    f.save(out / f"f{n[0]:04d}.png"); n[0] += 1


def title_card(tagline: str, fade_in=0.9, hold=1.6, fade_out=0.9) -> None:
    """Synthetic frames: the pixel logo (and a line of text) fades in on the pastel backdrop, holds, then fades out."""
    card = BG.copy(); d = ImageDraw.Draw(card)
    card.paste(LOGO, ((W - LOGO.width) // 2, 70), LOGO)
    tw = d.textlength(tagline, font=BODY)
    d.text(((W - tw) / 2, 70 + LOGO.height + 22), tagline, fill=(104, 88, 138), font=BODY)
    for i in range(int((fade_in + hold + fade_out) * FPS)):
        t = i / FPS
        a = t / fade_in if t < fade_in else 1.0 if t < fade_in + hold else max(0.0, 1 - (t - fade_in - hold) / fade_out)
        Image.blend(BG, card, a).save(out / f"f{n[0]:04d}.png"); n[0] += 1


def ramp(a: float, b: float, secs: float) -> None:
    """Record live frames while the veil moves from a to b (a fade between the scene and the backdrop)."""
    t0 = time.time()
    run(secs, lambda: veil.__setitem__(0, a + (b - a) * min(1.0, (time.time() - t0) / secs)))
    veil[0] = b


def run(seconds: float, each=None) -> None:
    end = time.time() + seconds
    nxt = time.time()
    while time.time() < end:
        loop = QEventLoop(); QTimer.singleShot(15, loop.quit); loop.exec()
        if time.time() >= nxt:
            if each: each()
            frame(); nxt += 1 / FPS


def scene(title, text, secs, action=None):
    caption[0], caption[1] = title, text
    if action: action()
    run(secs)


def type_and_send(msg):
    for i in range(1, len(msg) + 1):
        w.mini_input.setText(msg[:i]); run(0.07)
    run(0.3); w.mini_input.returnPressed.emit()


def settle(seconds):                                         # let the page load: NOT recorded, so the video never shows loading
    end = time.time() + seconds
    while time.time() < end:
        loop = QEventLoop(); QTimer.singleShot(20, loop.quit); loop.exec()


title_card("your 3D desktop companion")             # opening: logo fades in and out
veil[0] = 1.0
settle(8.0)
_av = getattr(w.sprite, "avatar", None)
assert _av is not None and _av.is_ready, "the 3D avatar did not load: refusing to record a video without her"
caption[0], caption[1] = "Meet Teto", "A translucent 3D desktop companion.\nShe blinks, breathes and follows your\ncursor with her eyes."
_probe = w.grab().toImage().convertToFormat(QImage.Format.Format_RGBA8888)
_opaque = sum(1 for x in range(0, _probe.width(), 4) for y in range(0, _probe.height(), 4) if _probe.pixelColor(x, y).alpha() > 200)
assert _opaque > 150, f"the grabbed window is empty ({_opaque} opaque samples): the avatar is not being captured"
ramp(1.0, 0.0, 0.9)                                          # fade from the logo into the first scene
run(2.2)
scene("Ask her anything", "Type in the little box under her.", 0.2)
type_and_send("hello")
scene("Answers stream in", "Her mouth moves with the words and\nher face shows the emotion of the answer.", 6.5)
scene("Another question", "Chats are saved to chat.txt if you like.", 0.2, lambda: None)
type_and_send("what can you do?")
scene("She reacts to everything", "Happy, surprised, thinking, sleepy...", 6.5)
caption[0], caption[1] = "Tease her a little", "Threaten her brain and she begs for bread\n(never rudely)."
type_and_send("I will remove your brain")
run(6.0)
scene("Nap time", "Leave her alone and she falls asleep.", 3.5, lambda: w.play("sleep", "sleep"))
scene("Light on resources", "Quality levels, a small window and a cache\nthat cleans itself, for low-end laptops.", 3, lambda: w.play("idle"))
ramp(0.0, 1.0, 0.9)                                          # fade the last scene out ...
title_card("github.com/IcarusWinged/MyTeto", fade_in=0.9, hold=2.0, fade_out=1.0)   # ... and close on the logo
w.close(); srv.shutdown()

def cute_beat(seconds: float, path: Path, bpm: int = 112, sr: int = 32000) -> None:
    """An original little chiptune-ish loop: soft kick, off-beat hats, bouncy bass, pentatonic pluck melody."""
    import wave
    import numpy as np
    n = int(seconds * sr); out = np.zeros(n); beat = 60 / bpm
    def add(t, sig, gain):
        i = int(t * sr); sig = sig[: max(0, n - i)]; out[i:i + len(sig)] += sig * gain
    def tone(f, dur, shape="tri", decay=6.0):
        x = np.arange(int(dur * sr)) / sr; ph = 2 * np.pi * f * x
        w = {"tri": 2 / np.pi * np.arcsin(np.sin(ph)), "sq": np.sign(np.sin(ph)) * 0.6, "sin": np.sin(ph)}[shape]
        return w * np.exp(-decay * x) * np.minimum(1, x * 400)
    def kick():
        x = np.arange(int(0.22 * sr)) / sr; f = 120 * np.exp(-x * 22) + 42
        return np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-x * 14)
    def hat():
        x = np.arange(int(0.05 * sr)) / sr; return np.random.default_rng(1).uniform(-1, 1, len(x)) * np.exp(-x * 90)
    def clap():
        x = np.arange(int(0.12 * sr)) / sr; return np.random.default_rng(2).uniform(-1, 1, len(x)) * np.exp(-x * 30)
    C = {"C": 261.63, "D": 293.66, "E": 329.63, "G": 392.0, "A": 440.0, "c": 523.25, "d": 587.33, "e": 659.25, "g": 783.99}
    prog = [("C", "E"), ("A", "c"), ("F", "A"), ("G", "d")]          # bass root / chord colour per bar
    bass = {"C": 65.41, "A": 55.0, "F": 87.31 / 1.0 / 1.5, "G": 49.0}
    mel = "e g e d c d e . g e d c A c d ."                           # 16 steps per 2 bars, repeated
    mel = mel.split()
    steps = int(seconds / (beat / 2)) + 1
    for k in range(steps):
        t = k * beat / 2; bar = (k // 8) % 4
        if k % 2 == 0:
            add(t, kick() if k % 4 == 0 else clap() * 0.6 if k % 4 == 2 else hat(), 0.55 if k % 4 == 0 else 0.25)
        else:
            add(t, hat(), 0.18)
        add(t, tone(bass[prog[bar][0]], beat * 0.45, "sq", 7), 0.16 if k % 2 == 0 else 0.1)
        m = mel[k % len(mel)]
        if m != ".":
            add(t, tone(C[m], beat * 0.9, "tri", 5), 0.24)
            add(t + beat / 4, tone(C[m] * 2, beat * 0.4, "sin", 12), 0.05)   # little sparkle echo
    out = np.tanh(out * 1.2) * 0.8
    fade = int(sr * 1.2); out[-fade:] *= np.linspace(1, 0, fade)
    pcm = (out * 32767).astype("<i2")
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(sr); f.writeframes(pcm.tobytes())


docs = ROOT / "docs"; docs.mkdir(exist_ok=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", str(out / "f%04d.png"),
                "-vf", "scale=960:-2,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", str(out / "silent.mp4")], check=True)
cute_beat(n[0] / FPS, out / "beat.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out / "silent.mp4"), "-i", str(out / "beat.wav"), "-c:v", "copy",
                "-c:a", "aac", "-b:a", "96k", "-shortest", "-movflags", "+faststart", str(docs / "demo.mp4")], check=True)
shutil.copy(out / "beat.wav", docs / "beat.wav") if False else None
subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", str(out / "f%04d.png"),
                "-vf", "scale=720:-1:flags=lanczos,tpad=stop_mode=clone:stop_duration=1.5,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=4",
                str(docs / "demo.gif")], check=True)
shutil.copy(out / f"f{n[0] // 2:04d}.png", docs / "preview.png")
print(f"{n[0]} frames; gif {(docs / 'demo.gif').stat().st_size / 1e6:.1f} MB, mp4 {(docs / 'demo.mp4').stat().st_size / 1e6:.1f} MB")
