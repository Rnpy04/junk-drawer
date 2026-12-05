"""Extract an inclusive page range from a PDF file."""

from __future__ import annotations

import argparse
from pathlib import Path

from PyPDF2 import PdfReader, PdfWriter


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract an inclusive page range from a PDF.")
    parser.add_argument("input", type=Path, help="Source PDF file")
    parser.add_argument("output", type=Path, help="Destination PDF file")
    parser.add_argument("start", type=int, help="First page to include (1-based)")
    parser.add_argument("end", type=int, help="Last page to include (1-based)")
    args = parser.parse_args()

    reader = PdfReader(args.input)
    if reader.is_encrypted and reader.decrypt("") == 0:
        raise SystemExit("The PDF is encrypted and requires a password.")

    total_pages = len(reader.pages)
    if args.start < 1 or args.end < args.start or args.end > total_pages:
        raise SystemExit(f"Choose an inclusive range between 1 and {total_pages}.")

    writer = PdfWriter()
    for index in range(args.start - 1, args.end):
        writer.add_page(reader.pages[index])

    with args.output.open("wb") as destination:
        writer.write(destination)
    print(f"Created {args.output} with pages {args.start}-{args.end}.")


if __name__ == "__main__":
    main()
