#!/usr/bin/env python3
"""Loopback-only Kokoro speech service used by the Raycast extension."""

from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import logging
import os
from pathlib import Path
import platform
import queue
import re
import secrets
import shutil
import signal
import subprocess
import threading
import time
import uuid

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro
from misaki.espeak import EspeakG2P

from text_utils import normalize_text, split_text

SERVICE_VERSION = "0.2.0"
MAX_TEXT_CHARACTERS = 25_000


class FloatingWidget:
    def __init__(self) -> None:
        self.enabled = platform.system() == "Windows"
        self.engine: Engine | None = None
        self.events: queue.Queue[tuple[str, str]] = queue.Queue()
        self.thread: threading.Thread | None = None

    def bind(self, engine: "Engine") -> None:
        self.engine = engine

    def start(self) -> None:
        if not self.enabled or self.thread:
            return
        self.thread = threading.Thread(target=self._run, name="kokoro-widget", daemon=True)
        self.thread.start()

    def show(self, state: str, message: str = "") -> None:
        if self.enabled:
            self.start()
            self.events.put((state, message))

    def _run(self) -> None:
        try:
            import tkinter as tk
        except Exception:  # noqa: BLE001 - widget is optional
            self.enabled = False
            return

        transparent = "#010203"
        panel = "#252525"
        control = "#303030"
        control_hover = "#3a3a3a"
        border = "#505050"
        fg = "#f4f4f4"
        muted = "#aaaaaa"
        track = "#484848"
        accent = "#8f9cff"
        danger = "#ff4d4f"
        width = 272
        height = 88
        glass_alpha = 0.95

        root = tk.Tk()
        root.withdraw()
        root.title("Kokoro Voice")
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        root.attributes("-alpha", 0.05)
        try:
            root.attributes("-transparentcolor", transparent)
        except tk.TclError:
            pass
        root.configure(bg=transparent)

        screen_width = root.winfo_screenwidth()
        screen_height = root.winfo_screenheight()
        x = max(0, int((screen_width - width) / 2))
        y = max(0, screen_height - height - 68)
        root.geometry(f"{width}x{height}+{x}+{y}")

        canvas = tk.Canvas(root, width=width, height=height, highlightthickness=0, bg=transparent)
        canvas.pack(fill="both", expand=True)

        def rounded_rect(x1: int, y1: int, x2: int, y2: int, radius: int, **kwargs: object) -> int:
            points = [
                x1 + radius,
                y1,
                x2 - radius,
                y1,
                x2,
                y1,
                x2,
                y1 + radius,
                x2,
                y2 - radius,
                x2,
                y2,
                x2 - radius,
                y2,
                x1 + radius,
                y2,
                x1,
                y2,
                x1,
                y2 - radius,
                x1,
                y1 + radius,
                x1,
                y1,
            ]
            return canvas.create_polygon(points, smooth=True, **kwargs)

        card_left = 6
        card_top = 6
        card_right = width - 6
        card_bottom = height - 6
        rounded_rect(card_left + 1, card_top + 2, card_right + 1, card_bottom + 2, 9, fill="#101010", outline="")
        rounded_rect(card_left, card_top, card_right, card_bottom, 9, fill=panel, outline=border, width=1)

        status_dot = canvas.create_oval(20, 25, 26, 31, fill=danger, outline="")
        title_id = canvas.create_text(34, 28, text="Lendo texto...", anchor="w", fill=fg, font=("Segoe UI", 8, "bold"))
        time_id = canvas.create_text(card_right - 14, 28, text="00:00 / 00:00", anchor="e", fill=muted, font=("Segoe UI", 8, "bold"))

        play_hit = rounded_rect(16, 49, 38, 71, 6, fill=control, outline="", tags=("button_pause",))
        play_icon = canvas.create_text(
            27,
            60,
            text="\ue768",
            anchor="center",
            fill=muted,
            font=("Segoe Fluent Icons", 9),
            tags=("button_pause",),
        )

        bar_x1 = 50
        bar_x2 = card_right - 46
        bar_y = 60
        progress_hit = canvas.create_line(
            bar_x1,
            bar_y,
            bar_x2,
            bar_y,
            fill=panel,
            width=16,
            capstyle=tk.ROUND,
            tags=("progress",),
        )
        progress_bg = canvas.create_line(
            bar_x1,
            bar_y,
            bar_x2,
            bar_y,
            fill=track,
            width=3,
            capstyle=tk.ROUND,
            tags=("progress",),
        )
        progress_fg = canvas.create_line(
            bar_x1,
            bar_y,
            bar_x1,
            bar_y,
            fill=accent,
            width=3,
            capstyle=tk.ROUND,
            tags=("progress",),
        )
        progress_knob = canvas.create_oval(
            bar_x1 - 3,
            bar_y - 3,
            bar_x1 + 3,
            bar_y + 3,
            fill=accent,
            outline=panel,
            width=1,
            state="hidden",
            tags=("progress",),
        )

        close_hit = rounded_rect(card_right - 36, 49, card_right - 14, 71, 6, fill=control, outline="", tags=("button_close",))
        close_icon = canvas.create_text(
            card_right - 25,
            60,
            text="\ue711",
            anchor="center",
            fill=muted,
            font=("Segoe Fluent Icons", 9),
            tags=("button_close",),
        )

        button_items: dict[str, tuple[int, int]] = {
            "pause": (play_hit, play_icon),
            "close": (close_hit, close_icon),
        }

        visible = False
        state = "idle"
        message = "Ready"
        frame = 0
        hide_at = 0.0
        current_alpha = 0.05
        last_runtime_state = "idle"

        def action(name: str) -> None:
            nonlocal current_alpha, hide_at, visible
            engine = self.engine
            if name == "close":
                if engine:
                    threading.Thread(target=engine.stop, args=(False,), daemon=True).start()
                visible = False
                hide_at = 0.0
                current_alpha = 0.05
                root.withdraw()
                return
            if not engine:
                return
            if name == "pause":
                current_status = engine.status()
                current = current_status["state"]
                if current == "paused":
                    threading.Thread(target=engine.resume, daemon=True).start()
                elif current == "playing":
                    threading.Thread(target=engine.pause, daemon=True).start()
                elif current == "idle" and float(current_status.get("durationSeconds") or 0) > 0:
                    threading.Thread(target=engine.restart, daemon=True).start()
            elif name in ("close", "stop"):
                threading.Thread(target=engine.stop, daemon=True).start()
                root.after(220, root.withdraw)

        def hover(name: str, active: bool) -> None:
            shape, text = button_items[name]
            canvas.itemconfigure(shape, fill=control_hover if active else control)
            canvas.itemconfigure(text, fill="#ffffff" if active else fg)

        for name in button_items:
            canvas.tag_bind(f"button_{name}", "<Button-1>", lambda _event, button=name: action(button))
            canvas.tag_bind(f"button_{name}", "<Enter>", lambda _event, button=name: hover(button, True))
            canvas.tag_bind(f"button_{name}", "<Leave>", lambda _event, button=name: hover(button, False))

        scrub = {"active": False, "position": 0.0, "duration": 0.0, "pending_until": 0.0}

        def scrub_position(event: tk.Event[tk.Misc], duration: float) -> float:
            ratio = max(0.0, min(1.0, (event.x - bar_x1) / (bar_x2 - bar_x1)))
            return duration * ratio

        def begin_scrub(event: tk.Event[tk.Misc]) -> str:
            engine = self.engine
            if not engine:
                return "break"
            status = engine.status()
            duration = float(status.get("durationSeconds") or 0)
            if duration <= 0 or status.get("state") not in ("playing", "paused", "idle"):
                return "break"
            scrub["active"] = True
            scrub["duration"] = duration
            scrub["position"] = scrub_position(event, duration)
            scrub["pending_until"] = 0.0
            return "break"

        def move_scrub(event: tk.Event[tk.Misc]) -> str:
            if scrub["active"]:
                scrub["position"] = scrub_position(event, scrub["duration"])
            return "break"

        def finish_scrub(event: tk.Event[tk.Misc]) -> str:
            if not scrub["active"]:
                return "break"
            position = scrub_position(event, scrub["duration"])
            scrub["position"] = position
            scrub["active"] = False
            scrub["pending_until"] = time.monotonic() + 0.8
            engine = self.engine
            if engine:
                threading.Thread(target=engine.seek, args=(position,), daemon=True).start()
            return "break"

        canvas.tag_bind("progress", "<ButtonPress-1>", begin_scrub)
        canvas.tag_bind("progress", "<B1-Motion>", move_scrub)
        canvas.tag_bind("progress", "<ButtonRelease-1>", finish_scrub)
        canvas.tag_bind("progress", "<Enter>", lambda _event: canvas.configure(cursor="hand2"))
        canvas.tag_bind("progress", "<Leave>", lambda _event: canvas.configure(cursor=""))

        drag = {"screen_x": 0, "screen_y": 0, "window_x": 0, "window_y": 0}

        def begin_drag(event: tk.Event[tk.Misc]) -> None:
            if event.y > 44:
                return
            drag.update(screen_x=event.x_root, screen_y=event.y_root, window_x=root.winfo_x(), window_y=root.winfo_y())

        def move_drag(event: tk.Event[tk.Misc]) -> None:
            if scrub["active"]:
                move_scrub(event)
                return
            if event.y > 48:
                return
            next_x = drag["window_x"] + event.x_root - drag["screen_x"]
            next_y = drag["window_y"] + event.y_root - drag["screen_y"]
            root.geometry(f"+{next_x}+{next_y}")

        canvas.bind("<ButtonPress-1>", begin_drag)
        canvas.bind("<B1-Motion>", move_drag)
        canvas.bind("<ButtonRelease-1>", finish_scrub)

        def format_time(seconds: float) -> str:
            total = max(0, int(seconds))
            return f"{total // 60:02d}:{total % 60:02d}"

        def refresh() -> None:
            nonlocal current_alpha, frame, hide_at, last_runtime_state, message, state, visible
            while True:
                try:
                    state, message = self.events.get_nowait()
                    visible = True
                    hide_at = 0.0
                    if current_alpha <= 0.05:
                        current_alpha = 0.18
                        root.attributes("-alpha", current_alpha)
                    root.deiconify()
                    root.lift()
                except queue.Empty:
                    break

            status = self.engine.status() if self.engine else {}
            current_state = str(status.get("state", state))
            position = float(status.get("positionSeconds") or 0)
            duration = float(status.get("durationSeconds") or 0)
            if scrub["active"]:
                position = scrub["position"]
                duration = scrub["duration"]
            elif scrub["pending_until"]:
                if time.monotonic() < scrub["pending_until"] and abs(position - scrub["position"]) > 0.35:
                    position = scrub["position"]
                    duration = scrub["duration"]
                else:
                    scrub["pending_until"] = 0.0
            if current_state in ("playing", "paused", "generating", "loading"):
                visible = True
                root.deiconify()
            elif visible and not hide_at:
                if last_runtime_state in ("playing", "paused"):
                    message = "Concluído"
                hide_at = time.monotonic() + (7.0 if current_state == "error" else 3.5)
            if hide_at and time.monotonic() >= hide_at:
                current_alpha = max(0.0, current_alpha - 0.08)
                root.attributes("-alpha", current_alpha)
                if current_alpha <= 0.05:
                    visible = False
                    hide_at = 0.0
                    root.withdraw()
            elif visible and current_alpha < glass_alpha:
                current_alpha = min(glass_alpha, current_alpha + 0.08)
                root.attributes("-alpha", current_alpha)

            last_error = status.get("lastError")
            if current_state == "loading":
                title = "Carregando..."
            elif current_state == "generating":
                title = "Preparando áudio..."
            elif current_state == "playing":
                title = "Lendo texto..."
            elif current_state == "paused":
                title = "Pausado"
            elif current_state == "error":
                title = "Erro ao ler"
            else:
                title = str(last_error or message or "Pronto")[:28]

            canvas.itemconfigure(title_id, text=title[:24])
            dot_fill = danger if current_state in ("loading", "generating", "playing") else "#6b7786"
            if current_state == "error":
                dot_fill = "#ff8a3d"
            elif current_state == "paused":
                dot_fill = accent
            canvas.itemconfigure(status_dot, fill=dot_fill)
            if duration > 0:
                canvas.itemconfigure(time_id, text=f"{format_time(position)} / {format_time(duration)}")
                end_x = bar_x1 + max(0.0, min(1.0, position / duration)) * (bar_x2 - bar_x1)
                canvas.coords(progress_fg, bar_x1, bar_y, end_x, bar_y)
                canvas.coords(progress_knob, end_x - 3, bar_y - 3, end_x + 3, bar_y + 3)
                canvas.itemconfigure(progress_knob, state="normal")
            elif current_state in ("loading", "generating"):
                canvas.itemconfigure(time_id, text="--:-- / --:--")
                travel = bar_x2 - bar_x1
                segment = max(22, int(travel * 0.24))
                offset = int((frame * 3) % (travel + segment)) - segment
                start_x = max(bar_x1, bar_x1 + offset)
                end_x = min(bar_x2, bar_x1 + offset + segment)
                canvas.coords(progress_fg, start_x, bar_y, max(start_x, end_x), bar_y)
                canvas.itemconfigure(progress_knob, state="hidden")
            else:
                canvas.itemconfigure(time_id, text="00:00 / 00:00")
                canvas.coords(progress_fg, bar_x1, bar_y, bar_x1, bar_y)
                canvas.itemconfigure(progress_knob, state="hidden")

            paused = current_state == "paused"
            pause_label = "\ue768" if paused else "\ue769"
            canvas.itemconfigure(button_items["pause"][1], text=pause_label)
            play_enabled = current_state in ("playing", "paused") or (current_state == "idle" and duration > 0)
            canvas.itemconfigure(play_icon, fill=fg if play_enabled else "#666666")

            last_runtime_state = current_state
            frame += 1
            root.after(55, refresh)

        root.after(55, refresh)
        root.mainloop()


class WindowsAudioPlayer:
    def __init__(self) -> None:
        self._alias = f"kokoro_{uuid.uuid4().hex}"
        self._duration_ms = 0
        self._lock = threading.RLock()
        self._requests: queue.Queue[tuple[str, int, queue.Queue[tuple[str, str | None]]]] = queue.Queue()
        self._thread = threading.Thread(target=self._run_mci, name="kokoro-mci", daemon=True)
        self._thread.start()

    def _run_mci(self) -> None:
        import ctypes

        winmm = ctypes.WinDLL("winmm")
        while True:
            command, buffer_size, response = self._requests.get()
            try:
                buffer = ctypes.create_unicode_buffer(buffer_size or 1)
                code = winmm.mciSendStringW(command, buffer, buffer_size, 0)
                if code:
                    error = ctypes.create_unicode_buffer(255)
                    winmm.mciGetErrorStringW(code, error, 255)
                    response.put(("", error.value or f"MCI command failed: {command}"))
                else:
                    response.put((buffer.value, None))
            except Exception as error:  # noqa: BLE001 - native worker boundary
                response.put(("", str(error)))

    def _send(self, command: str, buffer_size: int = 0) -> str:
        response: queue.Queue[tuple[str, str | None]] = queue.Queue(maxsize=1)
        self._requests.put((command, buffer_size, response))
        try:
            result, error = response.get(timeout=5)
        except queue.Empty as timeout_error:
            raise RuntimeError(f"MCI command timed out: {command}") from timeout_error
        if error:
            raise RuntimeError(error)
        return result

    def load(self, audio_path: Path, duration_seconds: float) -> None:
        with self._lock:
            self.close()
            self._duration_ms = max(1, int(duration_seconds * 1000))
            escaped = str(audio_path).replace('"', "")
            self._send(f'open "{escaped}" type waveaudio alias {self._alias}')
            self._send(f"set {self._alias} time format milliseconds")

    def play(self) -> None:
        with self._lock:
            self._send(f"play {self._alias}")

    def pause(self) -> bool:
        with self._lock:
            if self.mode() != "playing":
                return False
            self._send(f"pause {self._alias}")
            return True

    def resume(self) -> bool:
        with self._lock:
            if self.mode() != "paused":
                return False
            self._send(f"resume {self._alias}")
            return True

    def restart(self) -> bool:
        with self._lock:
            if self.mode() not in ("playing", "paused", "stopped"):
                return False
            self._send(f"seek {self._alias} to start")
            self._send(f"play {self._alias}")
            return True

    def seek(self, position_seconds: float, resume_after_seek: bool = True) -> bool:
        with self._lock:
            if self.mode() not in ("playing", "paused", "stopped"):
                return False
            target_ms = max(0, min(self._duration_ms, int(position_seconds * 1000)))
            self._send(f"seek {self._alias} to {target_ms}")
            self._send(f"play {self._alias}")
            if not resume_after_seek:
                self._send(f"pause {self._alias}")
            return True

    def stop(self) -> bool:
        with self._lock:
            if self.mode() in ("not ready", "closed"):
                return False
            try:
                self._send(f"stop {self._alias}")
            finally:
                self.close()
            return True

    def close(self) -> None:
        try:
            self._send(f"close {self._alias}")
        except RuntimeError:
            pass

    def mode(self) -> str:
        with self._lock:
            try:
                return self._send(f"status {self._alias} mode", 64).strip().lower()
            except RuntimeError:
                return "closed"

    def position_seconds(self) -> float:
        with self._lock:
            try:
                value = self._send(f"status {self._alias} position", 64).strip()
                return max(0.0, int(value or "0") / 1000)
            except (RuntimeError, ValueError):
                return 0.0

    def duration_seconds(self) -> float:
        return self._duration_ms / 1000


class Engine:
    def __init__(self, data_dir: Path, widget: FloatingWidget | None = None) -> None:
        self.data_dir = data_dir
        self.widget = widget
        self.cache_dir = data_dir / "cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.model_path = data_dir / "models" / "kokoro-v1.0.int8.onnx"
        self.voices_path = data_dir / "models" / "voices-v1.0.bin"
        self.kokoro: Kokoro | None = None
        self.g2p: dict[str, object] = {}
        self.player: subprocess.Popen[bytes] | subprocess.Popen[str] | None = None
        self.windows_player: WindowsAudioPlayer | None = WindowsAudioPlayer() if platform.system() == "Windows" else None
        self.session_id: str | None = None
        self.duration_seconds = 0.0
        self.current_voice: str | None = None
        self.current_chunks = 0
        self.state = "idle"
        self.last_error = ""
        self.last_activity = time.monotonic()
        self.state_lock = threading.RLock()
        self.generation_lock = threading.Lock()
        self.cancel_generation = threading.Event()

    def status(self) -> dict[str, object]:
        with self.state_lock:
            if self.player and self.player.poll() is not None:
                self.player = None
                if self.state == "playing":
                    self.state = "idle"
            position = 0.0
            if self.windows_player and self.session_id:
                mode = self.windows_player.mode()
                position = self.windows_player.position_seconds()
                if mode == "playing":
                    self.state = "playing"
                elif mode == "paused":
                    self.state = "paused"
                elif mode in ("stopped", "closed", "not ready") and self.state in ("playing", "paused"):
                    if mode == "stopped" and self.duration_seconds > 0:
                        position = min(self.duration_seconds, max(position, self.duration_seconds))
                    self.state = "idle"
            return {
                "service": "kokoro-raycast",
                "version": SERVICE_VERSION,
                "state": self.state,
                "modelLoaded": self.kokoro is not None,
                "playerRunning": self.player is not None or self.state in ("playing", "paused"),
                "lastError": self.last_error or None,
                "sessionId": self.session_id,
                "durationSeconds": self.duration_seconds,
                "positionSeconds": position,
                "voice": self.current_voice,
                "chunks": self.current_chunks,
            }

    def touch(self) -> None:
        self.last_activity = time.monotonic()

    def load(self) -> Kokoro:
        with self.state_lock:
            if self.kokoro is not None:
                return self.kokoro
            self.state = "loading"
        if self.widget:
            self.widget.show("loading", "Loading local voice model")
        logging.info("Loading Kokoro model")
        model = Kokoro(str(self.model_path), str(self.voices_path))
        with self.state_lock:
            self.kokoro = model
            self.state = "generating" if self.generation_lock.locked() else "idle"
        return model

    def stop(self, notify_widget: bool = True) -> bool:
        self.touch()
        self.cancel_generation.set()
        with self.state_lock:
            player = self.player
            self.player = None
            self.state = "idle"
        if player and player.poll() is None:
            try:
                player.terminate()
                player.wait(timeout=1.5)
            except subprocess.TimeoutExpired:
                player.kill()
            if self.widget and notify_widget:
                self.widget.show("idle", "Stopped")
            return True
        if self.windows_player and self.windows_player.stop():
            if self.widget and notify_widget:
                self.widget.show("idle", "Stopped")
            return True
        return False

    def pause(self) -> bool:
        self.touch()
        if not self.windows_player:
            return False
        paused = self.windows_player.pause()
        if paused:
            with self.state_lock:
                self.state = "paused"
            if self.widget:
                self.widget.show("paused", "Paused")
        return paused

    def resume(self) -> bool:
        self.touch()
        if not self.windows_player:
            return False
        resumed = self.windows_player.resume()
        if resumed:
            with self.state_lock:
                self.state = "playing"
            if self.widget:
                self.widget.show("playing", "Speaking")
        return resumed

    def restart(self) -> bool:
        self.touch()
        if not self.windows_player:
            return False
        restarted = self.windows_player.restart()
        if restarted:
            with self.state_lock:
                self.state = "playing"
            if self.widget:
                self.widget.show("playing", "Restarted")
        return restarted

    def seek(self, position_seconds: float) -> bool:
        self.touch()
        if not self.windows_player:
            return False
        with self.state_lock:
            was_paused = self.state == "paused"
        sought = self.windows_player.seek(position_seconds, resume_after_seek=not was_paused)
        if sought:
            with self.state_lock:
                self.state = "paused" if was_paused else "playing"
            if self.widget:
                self.widget.show("paused" if was_paused else "playing", "Paused" if was_paused else "Speaking")
        return sought

    def phonemize(self, text: str, language: str) -> str:
        g2p = self.g2p.get(language)
        if g2p is None:
            g2p = EspeakG2P(language=language)
            self.g2p[language] = g2p
        phonemes, _ = g2p(text)  # type: ignore[operator]
        return phonemes

    def _player_command(self, audio_path: Path) -> list[str]:
        system = platform.system()
        if system == "Darwin":
            return ["/usr/bin/afplay", str(audio_path)]
        for candidate in ("aplay", "paplay"):
            executable = shutil.which(candidate)
            if executable:
                return [executable, str(audio_path)]
        ffplay = shutil.which("ffplay")
        if ffplay:
            return [ffplay, "-nodisp", "-autoexit", "-loglevel", "quiet", str(audio_path)]
        raise RuntimeError("No supported system audio player was found.")

    def _start_player(self, audio_path: Path, session_id: str, duration: float) -> None:
        if self.windows_player:
            self.windows_player.load(audio_path, duration)
            with self.state_lock:
                self.session_id = session_id
                self.duration_seconds = duration
                self.state = "playing"
            if self.widget:
                self.widget.show("playing", "Speaking")
            self.windows_player.play()
            return

        player = subprocess.Popen(
            self._player_command(audio_path),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        with self.state_lock:
            self.player = player
            self.session_id = session_id
            self.duration_seconds = duration
            self.state = "playing"
        if self.widget:
            self.widget.show("playing", "Speaking")

    def speak(self, text: str, voice: str, language: str, speed: float) -> dict[str, object]:
        clean_text = normalize_text(text)
        if not clean_text:
            raise ValueError("Text cannot be empty.")
        if len(clean_text) > MAX_TEXT_CHARACTERS:
            raise ValueError(f"Text exceeds the {MAX_TEXT_CHARACTERS:,}-character runtime limit.")
        if not re.fullmatch(r"[a-z]{2}(?:-[a-z]{2})?", language):
            raise ValueError("Unsupported language identifier.")
        if not re.fullmatch(r"[a-z]{2}_[a-z0-9_]+", voice):
            raise ValueError("Invalid voice identifier.")
        if not 0.5 <= speed <= 2.0:
            raise ValueError("Speed must be between 0.5 and 2.0.")
        if self.generation_lock.locked():
            self.stop()
        if not self.generation_lock.acquire(timeout=10):
            raise RuntimeError("Previous speech is still finishing. Try again in a moment.")

        try:
            self.stop()
            self.cancel_generation.clear()
            self.touch()
            with self.state_lock:
                self.state = "generating"
                self.last_error = ""
                self.session_id = None
                self.duration_seconds = 0.0
                self.current_chunks = 0
            if self.widget:
                self.widget.show("generating", "Preparing audio")

            kokoro = self.load()
            chunks = split_text(clean_text)
            if not chunks:
                raise ValueError("Text cannot be empty.")
            sample_rate = 24_000
            generated: list[np.ndarray] = []
            for index, chunk in enumerate(chunks):
                if self.cancel_generation.is_set():
                    raise RuntimeError("Speech generation was cancelled.")
                logging.info("Generating chunk %s/%s (%s characters)", index + 1, len(chunks), len(chunk))
                if self.widget:
                    self.widget.show("generating", f"Generating {index + 1}/{len(chunks)}")
                phonemes = self.phonemize(chunk, language)
                samples, sample_rate = kokoro.create(
                    phonemes,
                    voice=voice,
                    speed=speed,
                    is_phonemes=True,
                )
                generated.append(np.asarray(samples, dtype=np.float32).reshape(-1))
                if index < len(chunks) - 1:
                    generated.append(np.zeros(int(sample_rate * 0.12), dtype=np.float32))

            audio = np.concatenate(generated)
            session_id = uuid.uuid4().hex
            audio_path = self.cache_dir / f"speech-{session_id}.wav"
            sf.write(audio_path, audio, sample_rate, subtype="PCM_16")
            self._remove_old_audio(except_path=audio_path)

            duration = len(audio) / sample_rate
            with self.state_lock:
                self.current_voice = voice
                self.current_chunks = len(chunks)
            self._start_player(audio_path, session_id, duration)
            return {
                "sessionId": session_id,
                "durationSeconds": duration,
                "voice": voice,
                "chunks": len(chunks),
            }
        except Exception as error:
            with self.state_lock:
                self.state = "error"
                self.last_error = str(error)
            if self.widget:
                self.widget.show("error", str(error))
            raise
        finally:
            self.generation_lock.release()
            self.touch()

    def _remove_old_audio(self, except_path: Path) -> None:
        for file in self.cache_dir.glob("speech-*.wav"):
            if file != except_path:
                try:
                    file.unlink()
                except OSError:
                    pass


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address: tuple[str, int], engine: Engine, idle_seconds: int, auth_token: str) -> None:
        super().__init__(address, Handler)
        self.engine = engine
        self.idle_seconds = idle_seconds
        self.auth_token = auth_token


class Handler(BaseHTTPRequestHandler):
    server: Server
    protocol_version = "HTTP/1.1"
    server_version = "KokoroVoice"
    sys_version = ""

    def log_message(self, format_string: str, *args: object) -> None:
        logging.info("%s - %s", self.address_string(), format_string % args)

    def _json(self, status: int, payload: dict[str, object]) -> None:
        encoded = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(encoded)

    def _authorized(self) -> bool:
        if self.client_address[0] not in ("127.0.0.1", "::1"):
            return False
        expected = f"Bearer {self.server.auth_token}"
        return secrets.compare_digest(self.headers.get("Authorization", ""), expected)

    def _body(self) -> dict[str, object]:
        if self.headers.get_content_type() != "application/json":
            raise ValueError("Content-Type must be application/json.")
        length = int(self.headers.get("Content-Length", "0"))
        if length < 0 or length > 1_000_000:
            raise ValueError("Request body is too large.")
        raw = self.rfile.read(length)
        return json.loads(raw or b"{}")

    def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
        if not self._authorized():
            self._json(403, {"error": "Forbidden"})
            return
        if self.path in ("/health", "/status"):
            self._json(200, self.server.engine.status())
        else:
            self._json(404, {"error": "Not found"})

    def do_POST(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
        if not self._authorized():
            self._json(403, {"error": "Forbidden"})
            return
        try:
            body = self._body()
            if self.path == "/speak":
                result = self.server.engine.speak(
                    text=str(body.get("text", "")),
                    voice=str(body.get("voice", "pf_dora")),
                    language=str(body.get("language", "pt-br")),
                    speed=float(body.get("speed", 1.0)),
                )
                self._json(200, result)
            elif self.path == "/stop":
                self._json(200, {"stopped": self.server.engine.stop()})
            elif self.path == "/pause":
                self._json(200, {"paused": self.server.engine.pause()})
            elif self.path == "/resume":
                self._json(200, {"resumed": self.server.engine.resume()})
            elif self.path == "/restart":
                self._json(200, {"restarted": self.server.engine.restart()})
            elif self.path == "/seek":
                self._json(200, {"sought": self.server.engine.seek(float(body.get("positionSeconds", 0)))})
            elif self.path == "/shutdown":
                self._json(200, {"stopped": self.server.engine.stop()})
                threading.Thread(target=self.server.shutdown, daemon=True).start()
            else:
                self._json(404, {"error": "Not found"})
        except ValueError as error:
            self._json(400, {"error": str(error)})
        except RuntimeError as error:
            self._json(409, {"error": str(error)})
        except Exception as error:  # noqa: BLE001 - HTTP boundary
            logging.exception("Request failed")
            self._json(500, {"error": str(error)})

    def do_OPTIONS(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
        self._json(405, {"error": "Method not allowed"})


def idle_monitor(server: Server) -> None:
    while True:
        time.sleep(10)
        if server.idle_seconds <= 0:
            continue
        status = server.engine.status()
        idle_for = time.monotonic() - server.engine.last_activity
        if status["state"] in ("idle", "error") and idle_for >= server.idle_seconds:
            logging.info("Idle timeout reached; shutting down")
            server.shutdown()
            return


def configure_logging(data_dir: Path) -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.FileHandler(data_dir / "server.log", encoding="utf-8")],
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=17860)
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--idle-timeout", type=int, default=15, help="Minutes; 0 disables automatic shutdown")
    parser.add_argument("--auth-token-file", required=True)
    args = parser.parse_args()
    data_dir = Path(args.data_dir).resolve()
    auth_token_file = Path(args.auth_token_file).resolve()
    auth_token = auth_token_file.read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"[a-f0-9]{64}", auth_token):
        raise RuntimeError("Runtime authentication token is invalid.")
    configure_logging(data_dir)
    widget = FloatingWidget()
    engine = Engine(data_dir, widget)
    widget.bind(engine)
    widget.start()
    server = Server(("127.0.0.1", args.port), engine, max(0, args.idle_timeout) * 60, auth_token)
    monitor = threading.Thread(target=idle_monitor, args=(server,), daemon=True)
    monitor.start()
    logging.info("Kokoro service listening on 127.0.0.1:%s", args.port)
    try:
        server.serve_forever(poll_interval=0.5)
    finally:
        engine.stop()
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
