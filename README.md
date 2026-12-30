<div align="center">

<img src="docs/media/banner-en.svg" alt="Viral Clipping Tool: one long video in, vertical clips out" width="100%">

[![CI](https://github.com/Kin9Zeus/Viral_Clipping_Tool/actions/workflows/install-test.yml/badge.svg?branch=main)](https://github.com/Kin9Zeus/Viral_Clipping_Tool/actions/workflows/install-test.yml)
[![Release](https://img.shields.io/github/v/release/Kin9Zeus/Viral_Clipping_Tool?color=EFFF00&labelColor=050505)](https://github.com/Kin9Zeus/Viral_Clipping_Tool/releases/latest)
![Platforms](https://img.shields.io/badge/platforms-Windows%20%7C%20macOS%20%7C%20Linux-00FFF9?labelColor=050505)
![Python](https://img.shields.io/badge/python-3.10%2B-00FFF9?labelColor=050505)
![Node](https://img.shields.io/badge/node-20%2B-00FFF9?labelColor=050505)
[![License](https://img.shields.io/badge/license-personal%20use-FF00C1?labelColor=050505)](LICENSE)

**English** · [Español](README.es.md)

</div>

Paste a YouTube link (or point it at a video file) and get **vertical 9:16 clips for YouTube Shorts and TikTok**: the strongest moments, cut on sentence boundaries, reframed, captioned with animation, loudness-normalized, with title, description and hashtags ready to paste.

It runs inside [Claude Code](https://claude.com/claude-code): **Claude picks the moments**, a local engine does everything else. No extra API keys, no render farm, no GPU required.

> [!NOTE]
> The interface (setup questions, messages and project notes) is in **Spanish**. Captions, titles and descriptions follow the language of the video.

<div align="center">
<img src="docs/media/demo-en.webp" alt="Three clips rendered by the engine: animated captions with emoji, a highlight that follows a moving object, and gameplay stacked over a facecam" width="100%">
<br>
<sub>Real engine output. The footage is synthetic, drawn for this demo.</sub>
</div>

## What it does

| Feature | What you get |
| --- | --- |
| 🎯 **Finds the moments** | Scores windows using YouTube's "most replayed" heatmap (when available), audio energy, speech rate, hook strength and sentence endings. Claude then reads the transcript and chooses. |
| 🎥 **Frames them** | Face tracking with a virtual camera, active-speaker detection when several people share the shot, and a blurred full-scene fallback when it is not sure. |
| 🎮 **Handles streams** | Detects a streamer's facecam over gameplay and stacks **game on top, camera below**. |
| 💬 **Captions them** | Word-by-word animated captions, hook title, progress bar, color emoji on the words that matter. |
| 🔦 **Points at things** | Circles, spotlights or arrows that **follow** what is being talked about. |
| 🔊 **Adds accents** | 13 short sound effects, synthesized by the engine, placed where the clip calls for them. |
| 🔍 **Checks itself** | Every clip is inspected for black or frozen frames, silent starts, loudness and hidden faces, and gets a contact sheet. |

## Every clip looks different

Ask for ten clips and you get ten looks, without specifying anything: **12 fonts, 8 palettes, 7 caption animations, 5 hook styles**, plus color grades, intros, emphasis effects and highlight markers. The choice is repeatable, so re-rendering clip 3 gives the same clip 3.

<img src="docs/media/styles.webp" alt="The same moment rendered six times, each with a different font, color and hook style" width="100%">

Prefer one fixed brand style? Turn it off in your profile or render with `--no-variety`. Six caption presets are built in: `pop`, `karaoke`, `clean`, `box`, `neon`, `comic`.

## How it works

<img src="docs/media/pipeline-en.svg" alt="Link, download, transcribe, pick, render, MP4 9:16" width="100%">

1. **Download** with yt-dlp, or adopt a local file.
2. **Transcribe** locally with faster-whisper, word by word.
3. **Pick**: Claude reads the transcript and selects clips by sentence number, so cuts never land mid-idea and timestamps are never invented.
4. **Render** with FFmpeg + libass to 1080×1920, then review.

## Quick start

**You need** [Claude Code](https://claude.com/claude-code). The installer takes care of Node.js 20+, Python 3.10+ and FFmpeg with libass (through `winget` on Windows, Homebrew on macOS and apt on Linux; if it needs administrator rights it shows you the command). Expect about 1 GB of downloads.

### The easy way

Download `ViralClippingTool.zip` from the [latest release](https://github.com/Kin9Zeus/Viral_Clipping_Tool/releases/latest), open Claude Code and say:

```text
Instala esto. Descomprime este zip, lee el archivo INSTALL.md y sigue sus pasos: /path/to/ViralClippingTool.zip
```

*("Install this. Unzip it, read INSTALL.md and follow its steps.")*

### From the repository

```bash
git clone https://github.com/Kin9Zeus/Viral_Clipping_Tool.git
cd Viral_Clipping_Tool
bash install.sh                                            # macOS / Linux
powershell -ExecutionPolicy Bypass -File install.ps1       # Windows
```

The setup creates `.venv`, installs the dependencies, downloads the face, speaker and object models (pinned and verified by SHA-256) and runs a diagnosis. macOS needs [Homebrew](https://brew.sh).

## Use

Open the folder with Claude Code. The first time, it asks a few questions about your style and saves them as your profile. After that:

```text
/clip https://www.youtube.com/watch?v=…
```

Your files land in `output/<video>/`: `NN-title.mp4`, a cover `.jpg` and a `.txt` with title, description and hashtags per platform. **Nothing is uploaded for you.**

| Command | What it does |
| --- | --- |
| `node scripts/clipper.mjs doctor` | Checks the installation |
| `node scripts/clipper.mjs selftest` | Renders synthetic videos and verifies the result |
| `node scripts/clipper.mjs preview-styles` | Sheet with the caption presets |
| `node scripts/clipper.mjs render <job> --clips 2,3` | Re-renders specific clips |
| `node scripts/clipper.mjs update-ytdlp` | Updates the downloader when YouTube changes |

**Updating:** if you installed from the zip, unzip the new one elsewhere and ask Claude Code to update following `INSTALL.md`; your profile, videos and notes are kept. If you cloned, `git pull` and run `node scripts/setup.mjs`.

## It remembers

The folder is also an [Obsidian](https://obsidian.md) vault. `Cerebro/` keeps design decisions, lessons learned and one note per video and clip processed. Record how your published clips performed (`/clip-aprender`) and the selection criteria adapt to them.

```text
engine/      Python engine: download, transcription, analysis, framing, captions, render
scripts/     launcher, setup, updater, zip builder
assets/      fonts, emoji (models are downloaded by setup)
perfiles/    one style profile per person (never committed)
Cerebro/     Obsidian vault
workspace/   intermediates            output/   finished clips
```

## Tested, and not yet

- **Tested:** developed on Windows 11; installation from the zip, self-test and a full render run in CI on **macOS (Apple Silicon)** and **Ubuntu**.
- **Not tested:** Intel Macs, videos several hours long, alternating-camera podcasts. Facecam detection has seen few real gameplay streams; if it misses, set the area with `--facecam x,y,w,h`.
- **Speed on an 8-thread CPU:** transcription ≈ 0.15× the video length (English monologue); rendering ≈ 2–3 minutes per minute of clip with style variety.
- YouTube may ask to "confirm you're not a bot" after many requests. The tool does not work around it: wait, use your own cookies (your call) or pass a local file.
- With several people on screen, speaker detection is not always sure; it then shows the whole scene.

## Responsible use

Clip only content you own or are allowed to edit, and respect the terms of the platforms you download from and publish to. The video is processed on your machine; the **transcript** is read by Claude Code to choose the moments. A `cookies.txt` is a credential: it stays local and is never committed.

## License

© 2026 Devleck. **Free for personal use**: install it, use it for your own clips (monetized channels included) and adapt it for yourself. Selling it, redistributing it or building a product or service on it requires written permission. See [`LICENSE`](LICENSE). Third-party components keep their own licenses: [`THIRD-PARTY-NOTICES.md`](THIRD-PARTY-NOTICES.md).

Questions or permissions: **contact@devleck.com** · Security reports: [`SECURITY.md`](SECURITY.md)

<div align="center">
<sub>Built by <a href="https://devleck.com">Devleck</a></sub>
</div>
