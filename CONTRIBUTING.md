# Contributing

## Development Setup

Requirements are listed in [docs/INSTALLATION.md](docs/INSTALLATION.md).

```bash
npm ci
npm run dev
```

Install the local runtime through **Setup Kokoro** before testing synthesis or playback changes.

## Checks

Run the complete validation suite before opening a pull request:

```bash
npm run typecheck
npm run lint
npm run test:runtime
npm run build
```

For Python syntax-only checks:

```bash
python -m py_compile assets/runtime/*.py
```

## Project Conventions

- Keep the Raycast layer small and use the runtime for synthesis and playback.
- Preserve loopback-only networking and authenticated requests.
- Do not add cloud telemetry or external TTS calls.
- Keep runtime dependencies pinned and avoid adding PyTorch-sized dependency trees.
- Add tests for text processing, installer validation, and state transitions when practical.
- Keep Windows subprocesses hidden during normal operation.
- Update `CHANGELOG.md` for user-visible behavior.

## Pull Requests

Describe the problem, root cause, behavior change, and validation performed. Include screenshots for widget or Raycast UI
changes and note platform-specific behavior.

Do not commit models, generated WAV files, runtime environments, logs, tokens, or local screenshots containing private
desktop content.
