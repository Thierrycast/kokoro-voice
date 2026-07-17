"""Small dependency-free text utilities shared by the Kokoro runtime and tests."""

from __future__ import annotations

import re


def normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    paragraphs = [re.sub(r"[ \t]+", " ", part).strip() for part in re.split(r"\n+", text)]
    return "\n".join(part for part in paragraphs if part)


def split_text(text: str, target_chars: int = 650, hard_limit: int = 900) -> list[str]:
    """Split prose at natural boundaries without feeding very long sequences to Kokoro."""
    normalized = normalize_text(text)
    if not normalized:
        return []

    sentences = re.split(r"(?<=[.!?…])\s+|\n+", normalized)
    chunks: list[str] = []
    current = ""

    def flush() -> None:
        nonlocal current
        if current.strip():
            chunks.append(current.strip())
        current = ""

    for sentence in (item.strip() for item in sentences if item.strip()):
        if len(sentence) > hard_limit:
            flush()
            remaining = sentence
            while len(remaining) > hard_limit:
                cut = remaining.rfind(" ", 0, hard_limit)
                if cut < hard_limit // 2:
                    cut = hard_limit
                chunks.append(remaining[:cut].strip())
                remaining = remaining[cut:].strip()
            current = remaining
            continue

        candidate = f"{current} {sentence}".strip()
        if current and len(candidate) > target_chars:
            flush()
            current = sentence
        else:
            current = candidate
    flush()
    return chunks
