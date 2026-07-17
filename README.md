# Kokoro Voice for Raycast

[![CI](https://github.com/Thierrycast/kokoro-voice/actions/workflows/ci.yml/badge.svg)](https://github.com/Thierrycast/kokoro-voice/actions/workflows/ci.yml)
[![Version](https://img.shields.io/github/v/release/Thierrycast/kokoro-voice)](https://github.com/Thierrycast/kokoro-voice/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-3da639.svg)](LICENSE)

Local, private text-to-speech for Raycast, powered by
[Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) and an optimized ONNX runtime.

![Kokoro Voice floating media player](docs/images/widget.png)

## Highlights

- Read selected text with a single global shortcut.
- Brazilian Portuguese voices Dora, Alex, and Santa, plus curated multilingual voices.
- Fully local speech generation with no API key or cloud TTS service.
- Floating Windows media player with play, pause, stop, elapsed time, and draggable seeking.
- Smart sentence-aware chunking for long selections.
- Guided, isolated runtime installation with verified model downloads.
- No terminal windows during normal use on Windows.
- Automatic runtime shutdown after an inactivity timeout.

## Commands

| Command                | Purpose                                                                 |
| ---------------------- | ----------------------------------------------------------------------- |
| **Read Selected Text** | Read the current selection immediately. Best used with a global hotkey. |
| **Speak Text**         | Paste or type text, select a voice and speed, then play it.             |
| **Choose Voice**       | Search voices, preview them, and select the default.                    |
| **Stop Speaking**      | Stop current playback immediately.                                      |
| **Setup Kokoro**       | Install, inspect, and test the local runtime.                           |

## Quick Start

Requirements: Raycast, Node.js 22.22.2+, Python 3.10-3.12, and internet access for the first setup.

```bash
git clone https://github.com/Thierrycast/kokoro-voice.git
cd kokoro-voice
npm install
npm run dev
```

Open **Setup Kokoro** in Raycast, install the runtime, and run **Test Active Voice**. Then assign a global shortcut to
**Read Selected Text** in Raycast Settings.

See [Installation](docs/INSTALLATION.md) for platform details and runtime management.

## Media Player

The floating player is currently available on Windows. It appears near the bottom of the active desktop while Kokoro
loads, generates, plays, pauses, or reports an error.

- Drag the progress bar while playing to seek and continue playback.
- Drag while paused to seek without resuming.
- Click play to resume or replay completed audio.
- Click close to stop playback and dismiss the player.
- Drag the upper area to reposition the player temporarily.

Core speech commands also support macOS; the custom floating player remains Windows-specific in this release.

## Documentation

- [Installation and setup](docs/INSTALLATION.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
- [Changelog](CHANGELOG.md)

## Development

```bash
npm ci
npm run typecheck
npm run lint
npm run test:runtime
npm run build
```

The extension bundle stays small. Setup creates an extension-owned Python environment and downloads approximately
350 MB of runtime dependencies and model data.

## Privacy and Security

Selected text is sent only to an authenticated service bound to `127.0.0.1`. Model files are verified with SHA-256,
request sizes are bounded, package versions are pinned, and generated audio remains inside the Raycast extension
support directory. See [SECURITY.md](SECURITY.md) for reporting guidance and the security model.

## Attribution

- Kokoro model and inference project: [hexgrad/Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M), Apache-2.0.
- Optimized ONNX runtime: [thewh1teagle/kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx), MIT.
- This Raycast extension: MIT.

The model is downloaded during setup and is not redistributed in this repository.
