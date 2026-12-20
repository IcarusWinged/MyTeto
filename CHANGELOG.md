# Changelog

## v3 (2026-12-21)

### New
- **Pixel-art MyTeto logo** (heart, baguette, sparkles) with a light rim so it stays visible on dark pages, shown at the top of the README.
- **Trailer video with a logo opening**: the pixel logo fades in, fades into the demo, and closes the video again. It is built in GitHub Actions (`demo-trailer` workflow, run from the Actions tab), never on your computer.
- **Speech bubble and typing box toggles**: right-click Teto to switch each one on or off separately (remembered between runs).
- **Beep instead of cussing**: symbol fillers like `%$#!@` (and any real swear word the model slips in) become a short beep when she reads aloud.
- **Voice**: picker, text-only reading (no code, links, emoji or symbols), and a pitch slider with Normal / High (default) / Extra high / Huge high presets. Zira is preferred when installed.
- **Faster replies**: connection opened at start-up, bubble restyle cached, redraw limited to about 12 per second while streaming.
- **Bubble text fits the font size**: bigger font shows fewer words, cut at a word with "…". The full answer is always in the chat window and `chat.txt`.
- **Recording mode** (`--record`): opaque window with a red glow and a taskbar button, for screen recorders that cannot capture a transparent window.
- **Cache hygiene**: RAM-only web cache, bounded chat memory, `--cache-info` / `--clear-cache`, and a watchdog that reloads the avatar if it freezes.
- **Teto only**: the other characters were removed; the avatar is the VRM 1.0 "Kasane_teto" model by AvgAtBest.

### Changed
- Funny, never rude, replies when you joke about deleting her brain or changing her model.
- README rewritten: centred header, feature table, step-by-step setup.
- Code is MIT licensed; the 3D model keeps its own licence (personal non-profit use only, see `models/README.md`).

### Fixed
- Chat bubble text no longer gets chopped in light or dark theme.
- Heart in the logo no longer loses its outline on dark backgrounds or on phones.

### Known limits
- Real-laptop frame rate and the transparent window have only been checked in CI and screenshots, not on every machine.
- "Huge high" is the highest pitch the system voice engine allows.
