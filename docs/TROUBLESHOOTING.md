# Troubleshooting

## Python 3.13 Is Found but Setup Refuses It

Kokoro Voice requires Python 3.10-3.12. Install Python 3.12 and retry. On Windows, the installer also detects Python
installed through the Python launcher and `uv`.

You can set an explicit executable in Raycast extension preferences, for example:

```text
C:\Python312\python.exe
```

## A Terminal Window Appears

Normal playback uses `pythonw.exe` with hidden process settings and should not open a terminal. Restart the extension and
runtime after updating. If setup is currently running, its output belongs inside **Setup Kokoro**, not an external shell.

## The Runtime Does Not Start

1. Open **Setup Kokoro** and select **Check Again**.
2. Confirm that the configured local service port is not used by another application.
3. Open the runtime folder and inspect `server.log`.
4. Verify that `.venv`, both model files, `runtime.json`, and `auth-token` exist.

The default port is `17860` and the service listens only on `127.0.0.1`.

## Playback Works Once and Then Fails

Check `server.log` for `409` responses. They indicate that the shortcut was invoked repeatedly while a previous request
was still generating. Allow the current generation to finish before triggering another selection. A future release will
replace this conflict response with a last-request-wins queue.

`ConnectionAbortedError` usually means the Raycast command closed before a long generation returned. The generated audio
may still play; the message does not indicate model corruption.

## `words count mismatch` Appears in the Log

This is a phonemizer alignment warning from the multilingual pipeline. It is non-fatal when the corresponding `/speak`
request finishes with HTTP 200 and audio plays normally.

## The Widget Is Missing

The custom floating media player is currently Windows-only. On Windows, verify that the runtime is running from
`pythonw.exe` and restart it after updating the extension.

## Pause or Seeking Does Not Behave Correctly

Update to version 0.2.0 or newer. Playback commands must run through the dedicated MCI worker introduced in 0.2.0.

Expected behavior:

- seeking while playing continues playback;
- seeking while paused remains paused;
- clicking play after completion restarts the audio.

## Reinstall the Runtime

1. Stop playback and let the runtime shut down.
2. Open the runtime folder from **Setup Kokoro**.
3. Remove that extension-owned runtime folder.
4. Run **Install Kokoro Runtime** again.

This removes only Kokoro Voice files. It does not remove the system Python installation.
