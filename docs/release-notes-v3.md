## MyTeto v3 - Fixes

- Chat window no longer glitches or loops when opening, closing or resizing it. Reopening an unchanged chat no longer re-renders every message, and opening an already-open chat does nothing.
- Chat text no longer gets cut off at the end of a long answer. It now fits the space at your font size, in light and dark.
- Replies start faster: the speech bubble no longer redraws on every streamed word.
- The speech bubble and the typing box can now be switched off separately.
- Teto no longer answers "I'll remove your brain" jokes rudely or threateningly. She replies funny and friendly.
- Cuss words are now random symbol fillers (like `%$#!@*`) that play a short beep, not real swear words.
- Voice no longer sounds male by default. It prefers Zira, has a voice picker and a pitch slider, and reads words only.
- The avatar page no longer freezes for good. A watchdog reloads it if it stops responding.
- The avatar's web view no longer fills the disk with cache. It is kept in memory and cleared on start and exit.
- Screen recorders can now capture her: `--record` mode gives an opaque window with a taskbar button, and the app clears Windows' "hide from capture" flag.
- The logo's heart is no longer cropped, and its outline shows on dark pages.
