<div align="center">

<img src="docs/logo.png" alt="MyTeto" width="300">

**A translucent 3D desktop companion and AI chat assistant, built to stay light on low-end laptops.**

<img src="docs/demo.gif" alt="MyTeto demo" width="640">

**[▶ Watch with sound (MP4, little chiptune beat)](https://github.com/IcarusWinged/MyTeto/blob/main/docs/demo.mp4)**

`v3` · `Windows` · `Linux` · `Python 3.13+` · `MIT code` · `VRM 1.0 avatar`

</div>

---

<div align="center">

## What it is

</div>

MyTeto puts a 3D **Kasane Teto** on your desktop. She sits in a transparent, always-on-top window, follows your cursor with her eyes, reacts with emotions, and answers your questions through a small typing box and speech bubble. The avatar is a VRM 1.0 model drawn with three.js inside a Qt web view.

<div align="center">

## Features

</div>

| | |
|---|---|
| **Chat** | Speech bubble plus a full chat window with markdown and code blocks. Bubble and typing box can each be switched off. The bubble shows what fits at your font size; the full answer is always in the chat box and `chat.txt`. |
| **Animation** | Breathing, blinking, eyes follow the cursor, sleep, think, talk with lip-sync, happy, wave, sad, shock, blush, nod, shake, tilt, bounce. |
| **Emotion** | Each answer starts with a hidden tag like `[joy]` that sets her face. No tag? A keyword guess is used. |
| **Any AI provider** | OpenRouter and others, or any OpenAI-compatible local server. Keys live in your OS keyring and are never sent to the model. |
| **Voice** (off by default) | Reads answers aloud with your system voice (prefers Microsoft Zira). Voice picker and pitch slider (high by default). Reads words only; symbol fillers like `%$#!@` become a short beep. |
| **Light on resources** | Quality levels (auto / high / medium / low, low by default), window capped to a fraction of your screen, RAM-only web cache, bounded chat memory, self-cleaning cache, and a watchdog that reloads the avatar if it freezes. |
| **Recording mode** | `--record` gives an opaque window with a red glow and a taskbar button, for recorders that can't capture a transparent window. |

<div align="center">

## How to set up

</div>

**1. Install Python 3.13 or newer** from [python.org](https://www.python.org/downloads/) (tick "Add python.exe to PATH" on Windows).

**2. Get the code and install the requirements**

    git clone https://github.com/IcarusWinged/MyTeto.git
    cd MyTeto
    python -m venv .venv
    .venv\Scripts\activate          (Linux: source .venv/bin/activate)
    pip install -r requirements.txt

**3. Add your AI key** (OpenRouter is a good start; get a key at [openrouter.ai](https://openrouter.ai/keys))

    python main.py --set-key openrouter

You can also paste it later from the app: right-click Teto, then API key.

**4. Run her**

    python main.py

**5. Talk to her.** Type in the box under her and press Enter. Right-click for settings, theme, quality, voice, chat options and quit; the tray icon has Show Teto and Quit.

**On a weak laptop?** She starts at the lowest quality. Try `python main.py --quality medium` if it runs smoothly.

**Command-line options**

    python main.py --quality low          # auto | high | medium | low
    python main.py --record               # recording-friendly window
    python main.py --set-key openrouter   # asks for the key (hidden)
    python main.py --clear-key openrouter
    python main.py --cache-info           # show cache size
    python main.py --clear-cache          # delete cached/temp data (settings, keys, chat.txt are kept)
    python main.py --version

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

The trailer above is generated from the real app by `python tools/make_demo.py`, built in GitHub Actions (workflow `demo-trailer`).

## Credits and licences
- **Code:** [MIT](LICENSE).
- **3D model:** "Kasane_teto" (VRM 1.0) by AvgAtBest, from https://hub.vroid.com/en/characters/2380021552825540458/models/8598324556439634561. Redistribution and modification allowed, credit not required, **personal non-profit use only** (no commercial or corporate use). The MIT licence does not cover the model; see `models/README.md`.
- Kasane Teto is a character from the UTAU community; this is an unofficial fan project.
- Rendering: [three.js](https://threejs.org) and [@pixiv/three-vrm](https://github.com/pixiv/three-vrm) (MIT).

## Chat box on/off and speed
Right-click Teto > "Chat box (typing box + bubble)" hides or shows the typing box and speech bubble (just the avatar is left; the choice is remembered, and "Open chat box" still opens the full chat window). Replies start faster: the connection is opened at start-up and the bubble redraws at most about 12 times a second while an answer streams.

Right-click Teto: "Speech bubble" and "Typing box" toggle separately. Voice (Settings > Chat): pitch is a slider (ticks, plays a sample when you let go) with Normal / High (default) / Extra high / Huge high presets; she reads only the words, and every symbol filler (her frustration cuss) becomes a short beep.
