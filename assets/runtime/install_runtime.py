#!/usr/bin/env python3
"""Install an isolated, pinned Kokoro ONNX runtime for the Raycast extension."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import urllib.request

RUNTIME_VERSION = "0.2.0"
MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx"
VOICES_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"
MODEL_SHA256 = "6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb"
VOICES_SHA256 = "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"


def log(message: str) -> None:
    print(message, flush=True)


def run(command: list[str]) -> None:
    log(f"> {' '.join(command)}")
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    assert process.stdout is not None
    for line in process.stdout:
        print(line, end="", flush=True)
    code = process.wait()
    if code != 0:
        raise RuntimeError(f"Command failed with exit status {code}: {command[0]}")


def supported_python_version(version: tuple[int, int]) -> bool:
    major, minor = version
    return major == 3 and 10 <= minor < 13


def existing_venv_is_supported(python: Path) -> bool:
    if not python.exists():
        return False
    try:
        output = subprocess.check_output(
            [str(python), "-c", "import sys; print(f'{sys.version_info[0]}.{sys.version_info[1]}')"],
            stderr=subprocess.STDOUT,
            text=True,
            timeout=10,
        ).strip()
        major, minor = (int(part) for part in output.split(".", 1))
        return supported_python_version((major, minor))
    except Exception:
        return False


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def download(url: str, destination: Path, minimum_size: int, maximum_size: int, expected_sha256: str) -> None:
    if destination.exists() and destination.stat().st_size >= minimum_size:
        if destination.stat().st_size <= maximum_size and sha256_file(destination) == expected_sha256:
            log(f"OK Reusing verified {destination.name}")
            return
        log(f"Replacing invalid {destination.name}")
        destination.unlink()

    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_suffix(destination.suffix + ".part")
    if partial.exists():
        partial.unlink()
    log(f"Downloading {destination.name}")
    request = urllib.request.Request(url, headers={"User-Agent": "Kokoro-Voice-RayCast/0.1"})
    with urllib.request.urlopen(request, timeout=60) as response, partial.open("wb") as output:
        if not response.geturl().lower().startswith("https://"):
            raise RuntimeError(f"Download was redirected to an insecure URL: {destination.name}")
        total = int(response.headers.get("Content-Length", "0"))
        if total and not minimum_size <= total <= maximum_size:
            raise RuntimeError(f"Download size is outside the expected range: {destination.name}")
        downloaded = 0
        last_report = -1
        while True:
            block = response.read(1024 * 1024)
            if not block:
                break
            output.write(block)
            downloaded += len(block)
            if downloaded > maximum_size:
                raise RuntimeError(f"Download exceeded the size limit: {destination.name}")
            if total:
                percent = int(downloaded * 100 / total)
                if percent >= last_report + 10:
                    log(f"  {percent}% ({downloaded // 1_048_576} MB)")
                    last_report = percent
    if partial.stat().st_size < minimum_size:
        partial.unlink(missing_ok=True)
        raise RuntimeError(f"Downloaded file is unexpectedly small: {destination.name}")
    if sha256_file(partial) != expected_sha256:
        partial.unlink(missing_ok=True)
        raise RuntimeError(f"Downloaded file failed integrity verification: {destination.name}")
    partial.replace(destination)
    log(f"OK Downloaded {destination.name}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", required=True)
    parser.add_argument("--assets-dir", required=True)
    args = parser.parse_args()

    if not supported_python_version(sys.version_info[:2]):
        raise RuntimeError("Kokoro requires Python 3.10 through 3.12.")

    target = Path(args.target).expanduser().resolve()
    assets = Path(args.assets_dir).resolve()
    target.mkdir(parents=True, exist_ok=True)
    venv = target / ".venv"
    python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if venv.exists() and not existing_venv_is_supported(python):
        log("Removing incompatible Python environment...")
        shutil.rmtree(venv)

    if not python.exists():
        log("Creating isolated Python environment...")
        run([sys.executable, "-m", "venv", str(venv)])

    run([str(python), "-m", "pip", "install", "--disable-pip-version-check", "--no-input", "--upgrade", "pip"])
    run(
        [
            str(python),
            "-m",
            "pip",
            "install",
            "--disable-pip-version-check",
            "--no-input",
            "kokoro-onnx==0.5.0",
            "soundfile==0.13.1",
            "misaki-fork==0.9.6",
        ]
    )

    models = target / "models"
    download(
        MODEL_URL,
        models / "kokoro-v1.0.int8.onnx",
        70_000_000,
        120_000_000,
        MODEL_SHA256,
    )
    download(
        VOICES_URL,
        models / "voices-v1.0.bin",
        1_000_000,
        10_000_000,
        VOICES_SHA256,
    )

    for filename in ("kokoro_server.py", "text_utils.py"):
        shutil.copy2(assets / filename, target / filename)

    manifest = {
        "runtimeVersion": RUNTIME_VERSION,
        "kokoroOnnxVersion": "0.5.0",
        "misakiVersion": "0.9.6",
        "model": "kokoro-v1.0.int8.onnx",
        "installedAt": int(time.time()),
        "python": sys.version.split()[0],
    }
    (target / "runtime.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    log("OK Kokoro runtime is ready")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:  # noqa: BLE001 - installer must surface a friendly final error
        log(f"ERROR: {error}")
        raise SystemExit(1)
