# Architecture

Kokoro Voice is split into a small Raycast extension and a local companion runtime.

```text
Raycast command
    |
    | authenticated HTTP on 127.0.0.1
    v
Python runtime
    |
    +-- text normalization and sentence-aware chunking
    +-- Misaki/eSpeak phonemization
    +-- Kokoro ONNX INT8 inference
    +-- WAV cache
    +-- native system playback
    +-- floating Windows media player
```

## Raycast Layer

The TypeScript layer owns command UX, preferences, selected-text access, voice selection, runtime installation, process
startup, and authenticated API calls.

| Module                      | Responsibility                                      |
| --------------------------- | --------------------------------------------------- |
| `src/read-selected-text.ts` | Zero-view selected-text workflow.                   |
| `src/speak-text.tsx`        | Text entry, voice, and speed form.                  |
| `src/choose-voice.tsx`      | Voice catalog, previews, and default selection.     |
| `src/setup-kokoro.tsx`      | Runtime installation and health checks.             |
| `src/runtime.ts`            | Runtime lifecycle, authentication, and HTTP client. |
| `src/settings.ts`           | Validated preferences and local state.              |

## Runtime Layer

`assets/runtime/kokoro_server.py` exposes a loopback-only HTTP service. It loads the model on demand, generates audio,
controls playback, reports status, and shuts down after the configured idle period.

On Windows, every MCI command runs through one dedicated worker thread. MCI aliases are thread-affine; serializing them
prevents false `stopped` states and makes pause, resume, restart, and seeking deterministic.

The floating player runs in a separate Tkinter thread inside `pythonw.exe`, so normal operation does not create terminal
windows. The widget calls the engine directly for low-latency controls while Raycast commands use the authenticated API.

## Request Flow

1. A Raycast command validates text length and preferences.
2. The client verifies or starts the local runtime.
3. The runtime authenticates the request with a per-installation token.
4. Text is normalized and split at sentence boundaries.
5. Each chunk is phonemized and synthesized by Kokoro ONNX.
6. Chunks are joined into a PCM WAV file.
7. Native playback starts and the widget tracks elapsed position.
8. Old audio is removed when the next session is created.

## Security Boundaries

- The server binds only to `127.0.0.1`.
- Every request requires a 256-bit random bearer token.
- JSON requests are limited to 1 MB and speech text to 25,000 characters at runtime.
- Model and voice assets are downloaded over HTTPS and verified with SHA-256.
- No selected text, audio, or telemetry is sent to a cloud service.

See [SECURITY.md](../SECURITY.md) for residual risks and vulnerability reporting.
