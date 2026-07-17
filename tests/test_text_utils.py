from __future__ import annotations

import sys
from pathlib import Path
import unittest

RUNTIME_ASSETS = Path(__file__).parents[1] / "assets" / "runtime"
sys.path.insert(0, str(RUNTIME_ASSETS))

from text_utils import normalize_text, split_text  # noqa: E402


class TextUtilsTests(unittest.TestCase):
    def test_normalizes_whitespace_and_paragraphs(self) -> None:
        self.assertEqual(normalize_text("  Olá   mundo.\r\n\r\n Próximo. "), "Olá mundo.\nPróximo.")

    def test_splits_at_sentence_boundaries(self) -> None:
        text = "Primeira frase curta. Segunda frase um pouco maior! Terceira frase?"
        chunks = split_text(text, target_chars=35, hard_limit=50)
        self.assertGreater(len(chunks), 1)
        self.assertEqual(" ".join(chunks), text)

    def test_hard_splits_long_unbroken_text(self) -> None:
        chunks = split_text("x" * 210, target_chars=60, hard_limit=80)
        self.assertEqual("".join(chunks), "x" * 210)
        self.assertTrue(all(len(chunk) <= 80 for chunk in chunks))


if __name__ == "__main__":
    unittest.main()
