import argparse
from pathlib import Path

import pymupdf


def read_pdf_text(pdf_path: Path) -> str:
    """Read embedded text from every page of a PDF."""
    with pymupdf.open(str(pdf_path)) as document:
        return "\n".join(page.get_text(sort=True) for page in document).strip()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Read text from a PDF invoice.")
    parser.add_argument("pdf_path", type=Path, help="Path to the PDF file")
    args = parser.parse_args()

    text = read_pdf_text(args.pdf_path)
    print(text or "No embedded text found. The PDF may require OCR.")