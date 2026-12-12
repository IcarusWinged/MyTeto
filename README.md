<p align="center"><img src="docs/logo.png" alt="MyTeto" width="360"></p>

<p align="center"><b>A translucent 3D desktop companion and AI chat assistant, built to stay light on low-end laptops.</b></p>

A translucent 3D **Kasane Teto** that lives on your desktop: she follows your cursor with her eyes, reacts with emotions, and answers your questions in a small chat box.

![MyTeto demo](docs/demo.gif)

**[▶ Watch with sound (MP4, little chiptune beat)](https://github.com/IcarusWinged/MyTeto/blob/main/docs/demo.mp4)**

## What it is
MyTeto is a desktop companion and AI chat assistant for Windows (also runs on Linux). Teto is a VRM 1.0 3D model drawn with three.js inside a Qt web view, on a transparent, always-on-top, draggable window. You type in the box under her, the answer streams into a speech bubble, and her mouth and face follow the words.

## What it does
- **Chats:** speech bubble (can be switched off, as can the typing box) plus a full chat window with markdown and code blocks. The bubble shows as much of the answer as fits at your font size (bigger font, fewer words); the full answer is always in the chat box and `chat.txt`.
- **Animates:** idle breathing and blinking, eyes follow the cursor, sleep, think, talk with lip-sync, happy, wave, sad, shock, blush, plus nod, shake, tilt and bounce gestures.
- **Shows emotion:** each answer starts with a hidden tag like `[joy]` that sets her expression. Without a tag, a keyword guess is used.
- **Uses your AI provider:** OpenRouter and other providers, or any OpenAI-compatible local server. Keys are stored in your OS keyring and never sent to the model.
- **Speaks (optional, off by default):** reads answers aloud with your system voice. Prefers Microsoft Zira when installed, with a voice picker and a pitch slider (high by default) in Settings. Symbol fillers like `%$#!@` become a short beep.
- **Stays light:** quality levels (auto, high, medium, low; low by default), a window capped to a fraction of your screen, an off-the-record web view with a RAM-only cache, bounded chat memory, a cache cleaner, and a watchdog that reloads the avatar if it freezes.
- **Records nicely:** `--record` gives an opaque window with a red glow behind her and a taskbar button, for screen recorders that can't capture a transparent window.

## Install and run
Python 3.13 or newer.

    pip install -r requirements.txt
    python main.py

Options:

    python main.py --quality low          # auto | high | medium | low
    python main.py --record               # recording-friendly window
    python main.py --set-key openrouter   # reads the key from stdin
    python main.py --clear-key openrouter
    python main.py --cache-info           # show cache size
    python main.py --clear-cache          # delete cached/temp data (settings, keys, chat.txt are kept)
    python main.py --version

Right-click Teto for Settings, theme, chat options, API key (paste or from clipboard), avatar quality, play animation, recording mode, clear cache and quit. A tray icon offers Show Teto and Quit.

## Settings
Provider, model, name, bubble and input colours and opacity, font, avatar size, 3D avatar quality, read answers aloud, voice, voice pitch and auto-save. Data lives in your user folder (`%APPDATA%\pet_assistant` on Windows, `~/.config/pet_assistant` on Linux; override with `PET_ASSISTANT_HOME`). Those folder and keyring names are kept from earlier versions so saved keys and settings keep working.

## Project layout

    main.py              entry point (window, tray)
    avatar/              Qt web view, local asset server, quality, sizing, lip-sync, web/ (three.js + three-vrm, vendored, no CDN)
    characters/teto/     persona (system prompts, canned lines)
    teto_core/           providers, API client, key and settings storage, cache hygiene
    services/            streaming workers, emotion tags, text-to-speech
    ui/                  main window (mixins), chat window, settings dialog, themes
    models/teto.vrm      the avatar model
    docs/                demo video and GIF
    tools/               unit checks, benchmarks, stress tests, animation check, demo maker

## Tests (also run in GitHub Actions on Windows and Linux)

    python tools/unit_checks.py       # quality, sizing, emotions, keys, cache, voice
    python tools/bench_avatar.py      # fps per quality level (headless Chromium)
    python tools/stress_avatar.py     # thousands of random avatar calls
    python tools/anim_check.py        # every animation must move; fps per state
    python tools/app_test.py          # chat, saving, layout (Qt, fake API server)
    python tools/teto_test.py         # 3D widget test
    python tools/record_test.py       # recording mode
    python tools/stress_widget.py     # streaming, quality, bubble fitting, watchdog, cache

The demo above is generated from the real app by `python tools/make_demo.py`.

## Credits and licences
- **Code:** [MIT](LICENSE).
- **3D model:** "Kasane_teto" (VRM 1.0) by AvgAtBest, from https://hub.vroid.com/en/characters/2380021552825540458/models/8598324556439634561. Redistribution and modification allowed, credit not required, **personal non-profit use only** (no commercial or corporate use). The MIT licence does not cover the model; see `models/README.md`.
- Kasane Teto is a character from the UTAU community; this is an unofficial fan project.
- Rendering: [three.js](https://threejs.org) and [@pixiv/three-vrm](https://github.com/pixiv/three-vrm) (MIT).

## Chat box on/off and speed
Right-click Teto > "Chat box (typing box + bubble)" hides or shows the typing box and speech bubble (just the avatar is left; the choice is remembered, and "Open chat box" still opens the full chat window). Replies start faster: the connection is opened at start-up and the bubble redraws at most about 12 times a second while an answer streams.

Right-click Teto: "Speech bubble" and "Typing box" toggle separately. Voice (Settings > Chat): pitch is a slider (ticks, plays a sample when you let go) with Normal / High (default) / Extra high / Huge high presets; she reads only the words, and every symbol filler (her frustration cuss) becomes a short beep.
