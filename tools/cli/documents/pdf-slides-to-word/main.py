#!/usr/bin/env python3
"""Convert every page of a PDF into one full page of a Word document.

Usage:
    python pdf_slides_to_word.py input.pdf output.docx

Install dependencies once:
    python -m pip install pymupdf python-docx pillow
"""

from __future__ import annotations

import argparse
import io
from pathlib import Path

import fitz  # PyMuPDF
from PIL import Image
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches


def pdf_to_word(pdf_path: Path, docx_path: Path, dpi: int = 160) -> None:
    """Write each PDF page as one centred image on its own Word page."""
    if not pdf_path.is_file():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")
    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError("The input file must be a PDF.")

    docx_path.parent.mkdir(parents=True, exist_ok=True)
    document = Document()
    section = document.sections[0]

    # Letter portrait page with narrow, practical margins.
    section.top_margin = Inches(0.45)
    section.bottom_margin = Inches(0.45)
    section.left_margin = Inches(0.45)
    section.right_margin = Inches(0.45)
    usable_width = section.page_width - section.left_margin - section.right_margin

    zoom = dpi / 72  # PDF units are points (72 points per inch).
    pdf = fitz.open(pdf_path)
    try:
        for index, page in enumerate(pdf):
            pixmap = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
            image = Image.open(io.BytesIO(pixmap.tobytes("png"))).convert("RGB")

            # python-docx accepts a file-like object; no temporary image files are needed.
            image_stream = io.BytesIO()
            image.save(image_stream, format="JPEG", quality=92, optimize=True)
            image_stream.seek(0)

            paragraph = document.add_paragraph()
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            paragraph.paragraph_format.space_before = Inches(0)
            paragraph.paragraph_format.space_after = Inches(0)
            paragraph.add_run().add_picture(image_stream, width=usable_width)

            # Exactly one PDF page per Word page.
            if index < len(pdf) - 1:
                document.add_page_break()
    finally:
        pdf.close()

    document.save(docx_path)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Put every PDF page on its own page in a Word document."
    )
    parser.add_argument("input_pdf", type=Path, help="Path to the source PDF")
    parser.add_argument("output_docx", type=Path, help="Path for the created DOCX")
    parser.add_argument(
        "--dpi",
        type=int,
        default=160,
        help="Image quality (default: 160; increase for tiny text)",
    )
    args = parser.parse_args()

    if args.dpi < 72:
        parser.error("--dpi must be at least 72")

    pdf_to_word(args.input_pdf, args.output_docx, args.dpi)
    print(f"Created: {args.output_docx.resolve()}")


if __name__ == "__main__":
    main()
