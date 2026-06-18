#!/usr/bin/env python3
"""Normalize OCR Markdown for easier Chinese keyword search."""

from __future__ import annotations

import argparse
import re
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = BASE_DIR / "sources" / "guangdong_15th_five_year_plan.ocr.md"
DEFAULT_OUTPUT = BASE_DIR / "sources" / "guangdong_15th_five_year_plan.ocr.search.txt"


def normalize_ocr_text(content: str) -> str:
    # Tesseract often inserts spaces between Chinese characters. Removing spaces
    # between CJK characters makes normal keyword search usable.
    previous = None
    current = content
    cjk = r"[\u3400-\u9fff]"
    while previous != current:
        previous = current
        current = re.sub(f"({cjk})[ \\t]+({cjk})", r"\1\2", current)
    current = re.sub(r"[ \t]{2,}", " ", current)
    return current


def main() -> int:
    parser = argparse.ArgumentParser(description="Normalize OCR text for Chinese keyword search.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    content = args.input.read_text(encoding="utf-8")
    normalized = normalize_ocr_text(content)
    args.output.write_text(normalized, encoding="utf-8")
    print(f"已生成：{args.output}")
    print(f"字符数：{len(normalized)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
