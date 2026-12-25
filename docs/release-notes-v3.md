## MyTeto v3

A translucent 3D Kasane Teto that lives on your desktop and chats with you. Light enough for a low-end laptop.

### Look
- New pixel-art MyTeto logo (heart, baguette, with a light rim so it shows on dark pages).
- README rewritten: feature table and step-by-step setup.
- New trailer with a logo opening and fades, built automatically in GitHub Actions.

### Chat and voice
- The speech bubble and the typing box can each be switched off from the right-click menu, and the choice is remembered.
- Bubble text is clipped to the room left at your font size (bigger font, fewer words), and replies start faster.
- Voice: Zira preferred, a voice picker, a pitch slider (high by default, presets up to "Huge high"), and it reads words only.
- Every symbol filler (her frustration "cuss", like `%$#!@*`) becomes a short beep.
- Brain-swap jokes get a funny, friendly reply. She never threatens you.
- Fixed the chat window glitch loop when opening, closing or resizing it.

### Stability and light weight
- Off-the-record web view with a RAM-only cache, bounded chat memory, `--cache-info` and `--clear-cache`, and a watchdog that reloads a frozen avatar.
- `--record` mode: opaque window with a red glow and a taskbar button, for screen recorders.

### Project
- Only Teto is included: VRM 1.0 "Kasane_teto" by AvgAtBest (personal non-profit use only). Code is MIT.
- Cleaned-up wording and package names. Settings and keys from earlier versions keep working.
- CI: unit checks, avatar benchmarks and stress tests, animation check, and Windows Qt tests including a chat-window regression test.

### Setup
```
git clone https://github.com/IcarusWinged/MyTeto.git
cd MyTeto
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt
python main.py --set-key openrouter
python main.py
```
Needs Python 3.13 or newer.
