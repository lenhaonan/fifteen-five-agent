#!/usr/bin/env python3
"""OCR scanned PDFs with local Tesseract and write searchable Markdown."""

from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

import pypdfium2 as pdfium


BASE_DIR = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = BASE_DIR / "sources" / "guangdong_15th_five_year_plan.pdf"
DEFAULT_OUTPUT = BASE_DIR / "sources" / "guangdong_15th_five_year_plan.ocr.md"
DEFAULT_META = BASE_DIR / "sources" / "guangdong_15th_five_year_plan.ocr_meta.json"
DEFAULT_TESSERACT = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")


def parse_pages(spec: str | None, total_pages: int) -> list[int]:
    if not spec:
        return list(range(total_pages))
    pages: set[int] = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            start_text, end_text = part.split("-", 1)
            start = int(start_text)
            end = int(end_text)
            pages.update(range(start, end + 1))
        else:
            pages.add(int(part))
    return [page - 1 for page in sorted(pages) if 1 <= page <= total_pages]


def ocr_image(tesseract: Path, image_path: Path, lang: str, psm: int) -> str:
    command = [
        str(tesseract),
        str(image_path),
        "stdout",
        "-l",
        lang,
        "--psm",
        str(psm),
    ]
    result = subprocess.run(command, check=False, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or f"Tesseract failed with exit code {result.returncode}")
    return result.stdout.strip()


def render_page(pdf: pdfium.PdfDocument, page_index: int, output: Path, scale: float) -> None:
    page = pdf[page_index]
    image = page.render(scale=scale).to_pil()
    image.save(output)


def main() -> int:
    parser = argparse.ArgumentParser(description="OCR a scanned PDF with local Tesseract.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--meta", type=Path, default=DEFAULT_META)
    parser.add_argument("--tesseract", type=Path, default=DEFAULT_TESSERACT)
    parser.add_argument("--lang", default="chi_sim+eng")
    parser.add_argument("--pages", help="1-based pages, for example: 1-5,66-68")
    parser.add_argument("--scale", type=float, default=2.8)
    parser.add_argument("--psm", type=int, default=6)
    parser.add_argument("--keep-images", action="store_true")
    args = parser.parse_args()

    if not args.tesseract.exists():
        raise FileNotFoundError(f"Tesseract not found: {args.tesseract}")

    pdf = pdfium.PdfDocument(str(args.input))
    total_pages = len(pdf)
    page_indexes = parse_pages(args.pages, total_pages)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.meta.parent.mkdir(parents=True, exist_ok=True)

    rendered_dir = BASE_DIR / "sources" / "ocr_pages"
    temp_context = None
    if args.keep_images:
        rendered_dir.mkdir(parents=True, exist_ok=True)
    else:
        temp_context = tempfile.TemporaryDirectory()
        rendered_dir = Path(temp_context.name)

    page_results: list[dict[str, object]] = []
    markdown: list[str] = [
        "# 广东省十五五规划纲要 OCR 全文",
        "",
        f"- OCR 引擎：{args.tesseract}",
        f"- 语言：{args.lang}",
        f"- PDF 总页数：{total_pages}",
        f"- 本次识别页数：{len(page_indexes)}",
        "",
    ]

    try:
        for page_index in page_indexes:
            page_number = page_index + 1
            image_path = rendered_dir / f"page_{page_number:03d}.png"
            render_page(pdf, page_index, image_path, args.scale)
            text = ocr_image(args.tesseract, image_path, args.lang, args.psm)
            page_results.append({
                "page": page_number,
                "chars": len(text),
                "image": str(image_path) if args.keep_images else None,
            })
            markdown.append(f"## Page {page_number}")
            markdown.append("")
            markdown.append(text if text else "[OCR未识别到文本]")
            markdown.append("")
            print(f"page {page_number}/{total_pages}: {len(text)} chars")
    finally:
        if temp_context is not None:
            temp_context.cleanup()

    args.output.write_text("\n".join(markdown), encoding="utf-8")
    meta = {
        "input": str(args.input),
        "output": str(args.output),
        "tesseract": str(args.tesseract),
        "lang": args.lang,
        "total_pdf_pages": total_pages,
        "ocr_pages": len(page_indexes),
        "total_chars": sum(int(item["chars"]) for item in page_results),
        "pages": page_results,
    }
    args.meta.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
