# Installation

## Requirements

- Raycast on Windows or macOS.
- Node.js 22.22.2 or newer for extension development.
- Python 3.10, 3.11, or 3.12 for the one-time runtime installation.
- Internet access during setup.

Python 3.13 is intentionally rejected because the pinned phonemization stack is not compatible with it.

## Install the Extension

```bash
git clone https://github.com/Thierrycast/kokoro-voice.git
cd kokoro-voice
npm install
npm run dev
```

Keep `npm run dev` running while using a development installation. Raycast will discover the extension and list its
commands automatically.

## Install the Runtime

1. Run **Setup Kokoro** in Raycast.
2. Select **Install Kokoro Runtime**.
3. Wait for the isolated environment, packages, model, and voice data to finish installing.
4. Select **Test Active Voice**.

The setup uses an extension-owned virtual environment and does not modify the system Python installation. The complete
runtime uses approximately 350 MB.

## Configure Shortcuts

Open Raycast Settings, find Kokoro Voice, and assign shortcuts. Suggested bindings:

- **Read Selected Text**: `Alt+Space` or another unassigned global shortcut.
- **Stop Speaking**: `Alt+Shift+Space`.

Raycast owns shortcut configuration; this extension does not force defaults.

## Runtime Location

Use **Setup Kokoro > Open Runtime Folder** to locate the current installation. It contains:

- `.venv/`: isolated Python packages;
- `models/`: verified ONNX model and voice data;
- `cache/`: the current generated audio;
- `server.log`: local runtime diagnostics;
- `auth-token`: the private loopback API token.

Do not commit or share the runtime folder.

## Update

```bash
git pull
npm install
npm run dev
```

The extension refreshes its bundled server utilities when the runtime starts. Run **Setup Kokoro** again only when a
release changes the runtime manifest or installation dependencies.

## Uninstall

Remove the development extension from Raycast, stop the Kokoro runtime, and delete the folder opened by
**Setup Kokoro > Open Runtime Folder**. No system-wide Python packages need to be removed.
