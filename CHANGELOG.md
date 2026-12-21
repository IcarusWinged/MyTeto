# Changelog

## v3 (2026-12-21)
**Look**
- New pixel-art MyTeto logo (heart, baguette, light rim so it shows on dark pages) at the top of the README.
- README rewritten: centred header, feature table, step-by-step setup.
- New trailer with a logo opening and fades, built automatically in GitHub Actions (`demo-trailer` workflow).

**Chat and voice**
- The speech bubble and the typing box can each be switched off from the right-click menu; the choice is remembered.
- Bubble text is clipped to the room left at your font size (bigger font, fewer words), and replies start faster: cached bubble style, throttled redraws, connection opened at start-up.
- Voice: Zira preferred, voice picker, pitch slider (high by default, presets up to "Huge high"), reads words only, and every symbol filler (her frustration cuss) becomes a short beep.
- Brain-swap jokes get a funny, friendly reply; she never threatens you.

**Stability and light weight**
- Off-the-record web view with a RAM-only cache, bounded chat memory, `--cache-info` / `--clear-cache`, and a watchdog that reloads a frozen avatar.
- `--record` mode: opaque window with a red glow and a taskbar button for screen recorders.

**Project**
- Only Teto is included (VRM 1.0 "Kasane_teto" by AvgAtBest, personal non-profit use). Code is MIT.
- Cleaned up wording and package names; settings and keys from earlier versions keep working.
- CI: unit checks, avatar benchmarks and stress tests, animation check, Windows Qt tests.
