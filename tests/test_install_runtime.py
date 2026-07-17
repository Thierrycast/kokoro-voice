from __future__ import annotations

import hashlib
from pathlib import Path
import sys
import tempfile
import unittest

RUNTIME_ASSETS = Path(__file__).parents[1] / "assets" / "runtime"
sys.path.insert(0, str(RUNTIME_ASSETS))

from install_runtime import download, sha256_file, supported_python_version  # noqa: E402


class InstallRuntimeTests(unittest.TestCase):
    def test_supported_python_range(self) -> None:
        self.assertTrue(supported_python_version((3, 10)))
        self.assertTrue(supported_python_version((3, 12)))
        self.assertFalse(supported_python_version((3, 13)))
        self.assertFalse(supported_python_version((2, 12)))

    def test_sha256_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "asset.bin"
            path.write_bytes(b"kokoro")
            self.assertEqual(sha256_file(path), hashlib.sha256(b"kokoro").hexdigest())

    def test_verified_download_is_reused_without_network(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "asset.bin"
            content = b"verified-model"
            path.write_bytes(content)
            download(
                "https://invalid.example/unused",
                path,
                minimum_size=1,
                maximum_size=100,
                expected_sha256=hashlib.sha256(content).hexdigest(),
            )
            self.assertEqual(path.read_bytes(), content)


if __name__ == "__main__":
    unittest.main()
