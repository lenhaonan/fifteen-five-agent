#!/usr/bin/env python3
"""Extract text from the source PDF when an OCR-capable environment is available.

This script first tries embedded text extraction. The Guangdong 15th Five-Year
Plan PDF currently stored in sources/ is a scanned PDF, so embedded extraction
will likely produce little text unless OCR has already been applied.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pdfplumber


DEFAULT_INPUT = Path(__file__).resolve().parents[1] / "sources" / "guangdong_15th_five_year_plan.pdf"
DEFAULT_OUTPUT = Path(__file__).resolve().parents[1] / "sources" / "guangdong_15th_five_year_plan.extracted.md"
DEFAULT_META = Path(__file__).resolve().parents[1] / "sources" / "guangdong_15th_five_year_plan.extraction_meta.json"


def extract_embedded_text(input_pdf: Path, max_pages: int | None = None) -> tuple[list[str], list[int], int]:
    pages: list[str] = []
    char_counts: list[int] = []
    with pdfplumber.open(input_pdf) as pdf:
        total_pages = len(pdf.pages)
        selected_pages = pdf.pages[:max_pages] if max_pages else pdf.pages
        for page in selected_pages:
            text = page.extract_text() or ""
            pages.append(text.strip())
            char_counts.append(len(text.strip()))
    return pages, char_counts, total_pages


def write_markdown(pages: list[str], output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    chunks: list[str] = ["# 广东省十五五规划纲要全文提取\n"]
    for index, text in enumerate(pages, start=1):
        chunks.append(f"\n## Page {index}\n")
        chunks.append(text if text else "[无可提取文本，可能需要 OCR]")
        chunks.append("\n")
    output.write_text("\n".join(chunks), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract embedded text from the Guangdong 15th Five-Year Plan PDF.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--meta", type=Path, default=DEFAULT_META)
    parser.add_argument("--max-pages", type=int, help="Only inspect the first N pages.")
    parser.add_argument("--no-output", action="store_true", help="Only write metadata, not extracted markdown.")
    args = parser.parse_args()

    pages, char_counts, total_pages = extract_embedded_text(args.input, args.max_pages)
    if not args.no_output:
        write_markdown(pages, args.output)

    meta = {
        "input": str(args.input),
        "output": None if args.no_output else str(args.output),
        "total_pdf_pages": total_pages,
        "inspected_pages": len(pages),
        "total_chars": sum(char_counts),
        "nonempty_pages": sum(1 for count in char_counts if count > 0),
        "note": "If total_chars is very low, the PDF is scanned and requires OCR before full-text search."
    }
    args.meta.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
