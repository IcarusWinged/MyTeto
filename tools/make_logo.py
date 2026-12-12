"""Draws docs/logo.png: a pixel-art 'MyTeto' wordmark (hand-made 5x7 pixel letters) with a little heart and baguette.
    python tools/make_logo.py"""
from pathlib import Path
from PIL import Image

G = {  # 5x7 pixel letters
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "y": ["00000", "00000", "10001", "10001", "01111", "00001", "01110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "e": ["00000", "00000", "01110", "10001", "11111", "10000", "01110"],
    "t": ["00100", "00100", "11111", "00100", "00100", "00100", "00011"],
    "o": ["00000", "00000", "01110", "10001", "10001", "10001", "01110"],
}
OUT, FILL, SHINE = (126, 52, 92), None, (255, 255, 255)
COL = {"M": (255, 107, 157), "y": (255, 160, 190), "T": (255, 77, 109), "e": (120, 190, 255), "t": (160, 214, 255), "o": (255, 214, 120)}
HEART = ["011000110", "111101111", "111111111", "111111111", "011111110", "001111100", "000111000", "000010000"]
BREAD = ["00001110", "00111111", "01111111", "11111110", "11111100", "01111000"]


def put(px, x, y, c):
    if 0 <= x < px.width and 0 <= y < px.height:
        px.putpixel((x, y), c + (255,) if len(c) == 3 else c)


W, H = 54, 36
im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
mask = Image.new("L", (W, H), 0)
cells = {}                                               # (x,y) -> colour
x0 = 3
for ch in "MyTeto":
    for r, row in enumerate(G[ch]):
        for c, v in enumerate(row):
            if v == "1":
                cells[(x0 + c, 12 + r)] = COL[ch]
    x0 += 6 + (0 if ch != "y" else 0)
for r, row in enumerate(HEART):                           # heart above the final 'o'
    for c, v in enumerate(row):
        if v == "1":
            cells[(x0 - 8 + c, 0 + r)] = (255, 90, 120)
cells[(x0 - 8 + 1, 1)] = (255, 200, 215)
cells[(x0 - 8 + 2, 1)] = (255, 170, 190)
bx = 1
for r, row in enumerate(BREAD):                           # baguette on the left, under the M's tail
    for c, v in enumerate(row):
        if v == "1":
            cells[(bx + c, 21 + r)] = (236, 178, 96) if (r + c) % 4 else (214, 146, 66)
cells.update({(bx + 3, 22): (255, 226, 160), (bx + 5, 23): (255, 226, 160)})
PAD = 5                                                   # room for the outline so nothing is cropped
cells = {(x + PAD, y + PAD): c for (x, y), c in cells.items()}
for (x, y), c in cells.items():                           # dark outline around everything
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
        if (x + dx, y + dy) not in cells:
            put(im, x + dx, y + dy, OUT)
outline = {(x, y) for x in range(W) for y in range(H) if im.getpixel((x, y))[3] and (x, y) not in cells}
for (x, y) in outline:                                    # light rim so the outline never vanishes on a dark page
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        if (x + dx, y + dy) not in cells and (x + dx, y + dy) not in outline:
            put(im, x + dx, y + dy, (255, 240, 246))
for (x, y), c in cells.items():
    put(im, x, y, c)
for (x, y), c in cells.items():                           # light top edge shine on the letters
    if (x, y - 1) not in cells and 16 <= y < 19:
        put(im, x, y, tuple(min(255, v + 40) for v in c))
for (x, y) in ((7, 3), (10, 6), (49, 17), (50, 30)):        # sparkles
    for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
        put(im, x + dx, y + dy, (255, 255, 255))
Path("docs").mkdir(exist_ok=True)
im.resize((W * 6, H * 6), Image.NEAREST).save("docs/logo.png")      # 300 px wide: shown 1:1 so phones do not blur the pixels                # crisp big version
bg = Image.new("RGBA", (W * 12, H * 12), (255, 246, 232, 255)); bg.alpha_composite(im.resize((W * 12, H * 12), Image.NEAREST))
bg.save("docs/logo_preview.png")
im.resize((W * 4, H * 4), Image.NEAREST).save("docs/logo_small.png")
print("saved docs/logo.png", im.size)
