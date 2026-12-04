#!/usr/bin/env python3
"""Place slide-specific notes directly beneath their matching slide image.

Usage:
    python assemble_slides_with_notes.py slides.docx notes.txt completed.docx

The notes file is split using headings such as ``اسلاید ۳۳`` or
``اسلاید 33``.  A section is placed below the image whose ordinal position is
that slide number (or whose number is shifted by --first-slide).  Long text is
allowed to flow naturally onto new Word pages before the following image.
"""

from __future__ import annotations

import argparse
import io
import re
import sys
from collections import OrderedDict
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt


SLIDE_HEADING = re.compile(
    r"^\s*(?:اسلاید|slide)\s*[:ـ\-–—]?\s*([0-9۰-۹]+)\b.*$",
    re.IGNORECASE,
)
PERSIAN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")


def parse_notes(path: Path, preface_slide: int | None) -> OrderedDict[int, str]:
    """Return ``slide number -> note text`` from a UTF-8 notes file."""
    raw_lines = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").split("\n")
    sections: OrderedDict[int, list[str]] = OrderedDict()
    preface: list[str] = []
    active_slide: int | None = None

    for line in raw_lines:
        match = SLIDE_HEADING.match(line)
        if match:
            active_slide = int(match.group(1).translate(PERSIAN_DIGITS))
            sections.setdefault(active_slide, [])
            continue  # The slide label is an instruction, not part of its note.
        if active_slide is None:
            preface.append(line)
        else:
            sections[active_slide].append(line)

    if any(line.strip() for line in preface):
        target = preface_slide
        if target is None and sections:
            target = next(iter(sections)) - 1
        if target is None:
            raise ValueError(
                "متن هیچ عنوانی مانند «اسلاید ۱» ندارد؛ "
                "یا عنوان اضافه کنید یا --preface-slide را مشخص کنید."
            )
        if target in sections:
            sections[target] = preface + [""] + sections[target]
        else:
            sections = OrderedDict([(target, preface), *sections.items()])

    return OrderedDict(
        (number, "\n".join(lines).strip())
        for number, lines in sections.items()
        if "\n".join(lines).strip()
    )


def image_runs(source: Document):
    """Yield (image bytes, width, height) in the same order as the document."""
    for paragraph in source.paragraphs:
        for run in paragraph.runs:
            for drawing in run._element.findall(".//" + qn("w:drawing")):
                blip = drawing.find(".//" + qn("a:blip"))
                extent = drawing.find(".//" + qn("wp:extent"))
                if blip is None or extent is None:
                    continue
                relationship_id = blip.get(qn("r:embed"))
                if not relationship_id:
                    continue
                part = source.part.related_parts[relationship_id]
                yield part.blob, int(extent.get("cx")), int(extent.get("cy"))


def set_run_font(run, size: float = 11) -> None:
    run.font.name = "Arial"
    run.font.size = Pt(size)
    fonts = run._element.get_or_add_rPr().get_or_add_rFonts()
    fonts.set(qn("w:ascii"), "Arial")
    fonts.set(qn("w:hAnsi"), "Arial")
    fonts.set(qn("w:cs"), "Arial")
    rtl = OxmlElement("w:rtl")
    run._element.get_or_add_rPr().append(rtl)


def add_note(doc: Document, text: str) -> None:
    """Add a right-to-left-friendly note while preserving blank paragraphs."""
    for line in text.split("\n"):
        paragraph = doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        paragraph.paragraph_format.space_after = Pt(6)
        paragraph.paragraph_format.line_spacing = 1.15
        paragraph._p.get_or_add_pPr().append(OxmlElement("w:bidi"))
        run = paragraph.add_run(line)
        set_run_font(run)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slides_docx", type=Path, help="Word file containing one slide image per page")
    parser.add_argument("notes_txt", type=Path, help="UTF-8 text file with headings such as اسلاید ۳۳")
    parser.add_argument("output_docx", type=Path, help="Path for the completed Word file")
    parser.add_argument(
        "--first-slide", type=int, default=1,
        help="number represented by the first image (default: 1)",
    )
    parser.add_argument(
        "--preface-slide", type=int,
        help="slide for text before the first heading; default: one less than first heading",
    )
    args = parser.parse_args()

    notes = parse_notes(args.notes_txt, args.preface_slide)
    source = Document(args.slides_docx)
    pictures = list(image_runs(source))
    if not pictures:
        raise ValueError("هیچ تصویر در پاراگراف‌های فایل Word پیدا نشد.")

    output = Document()
    section = output.sections[0]
    # Preserve the source page size so images retain their intended scale.
    source_section = source.sections[0]
    section.page_width = source_section.page_width
    section.page_height = source_section.page_height
    section.top_margin = source_section.top_margin
    section.bottom_margin = source_section.bottom_margin
    section.left_margin = source_section.left_margin
    section.right_margin = source_section.right_margin

    used = set()
    for index, (blob, width, height) in enumerate(pictures):
        slide_number = args.first_slide + index
        if index:
            output.add_page_break()
        picture_paragraph = output.add_paragraph()
        picture_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        picture_paragraph.add_run().add_picture(io.BytesIO(blob), width=width, height=height)
        if slide_number in notes:
            add_note(output, notes[slide_number])
            used.add(slide_number)

    args.output_docx.parent.mkdir(parents=True, exist_ok=True)
    output.save(args.output_docx)

    missing = [number for number in notes if number not in used]
    print(f"Created: {args.output_docx}")
    print(f"Images found: {len(pictures)}")
    print(f"Text sections inserted: {len(used)}")
    if missing:
        print("Warning: no matching image for slide(s): " + ", ".join(map(str, missing)), file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
