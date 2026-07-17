# Kokoro Voice Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versions follow
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.0] - 2026-07-16

### Added

- Floating crystal-style Windows media player with loading, playing, paused, completed, and error states.
- Play, pause, resume, restart, stop, and draggable seek controls.
- Real elapsed and total playback time with synchronized progress.
- Per-installation bearer token for the loopback runtime API.
- SHA-256 verification and download-size limits for model assets.
- Smooth widget transitions, hover states, dragging, and bottom-center placement.

### Changed

- Replaced PowerShell-based Windows playback with a dedicated native MCI worker thread.
- Started the runtime with `pythonw.exe` and hidden process settings to prevent terminal windows.
- Improved Python 3.10-3.12 detection, including `uv` and `py` launcher installations.
- Improved runtime startup locking, port-conflict reporting, and user-facing errors.
- Updated the development `esbuild` dependency to a patched release.

### Fixed

- Fixed Windows character-encoding failures in the installer.
- Fixed playback state becoming idle while audio was still playing.
- Fixed the widget disappearing or reopening after stop.
- Fixed elapsed-time formatting for audio longer than one minute.
- Fixed paused seeking so it stays paused until explicitly resumed.

## [0.1.0] - 2026-07-16

- Read selected text aloud with a single Raycast command.
- Add a text-entry form with voice and speed controls.
- Add a searchable voice browser with previews and a persistent default.
- Support Brazilian Portuguese, English, Spanish, French, Italian, and Hindi voices.
- Add a guided local runtime installer using quantized Kokoro ONNX.
- Add sentence-aware chunking, native system playback, stop control, and idle shutdown.

[0.2.0]: https://github.com/Thierrycast/kokoro-voice/releases/tag/v0.2.0
[0.1.0]: https://github.com/Thierrycast/kokoro-voice/releases/tag/v0.1.0
