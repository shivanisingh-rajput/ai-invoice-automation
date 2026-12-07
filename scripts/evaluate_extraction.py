from pathlib import Path
from tempfile import TemporaryDirectory

import pymupdf
from pydantic import ValidationError

from app.services.field_extractor import extract_invoice
from app.services.pdf_reader import read_pdf_text


EXPECTED = {
    "vendor": "Bright Office Supplies",
    "invoice_number": "INV-EVAL-01",
    "invoice_date": "2026-12-07",
    "currency": "INR",
    "subtotal": "1000.00",
    "tax": "180.00",
    "total": "1180.00",
}

STANDARD = """INVOICE
Vendor: Bright Office Supplies
Invoice Number: INV-EVAL-01
Invoice Date: 2026-12-07
Currency: INR
Subtotal: 1000.00
Tax: 180.00
Total: 1180.00"""

REORDERED = """INVOICE
Invoice Date: 2026-12-07
Invoice Number: INV-EVAL-01
Vendor: Bright Office Supplies
Currency: INR
Subtotal: 1000.00
Tax: 180.00
Total: 1180.00"""

VALID_CASES = {
    "Standard labels": STANDARD,
    "Reordered fields": REORDERED,
    "Alternate labels": STANDARD.replace("Vendor:", "Supplier:").replace(
        "Invoice Number:", "Invoice No:"
    ),
}

INVALID_TOTAL = STANDARD.replace("Total: 1180.00", "Total: 1100.00")


def write_pdf(path: Path, text: str) -> None:
    with pymupdf.open() as document:
        page = document.new_page()
        page.insert_text((72, 72), text, fontsize=12)
        document.save(path)


def main() -> None:
    field_matches = dict.fromkeys(EXPECTED, 0)
    accepted = 0

    with TemporaryDirectory() as directory:
        pdf_path = Path(directory) / "evaluation_invoice.pdf"

        for name, text in VALID_CASES.items():
            write_pdf(pdf_path, text)

            try:
                invoice = extract_invoice(read_pdf_text(pdf_path))
            except ValueError as error:
                print(f"{name}: rejected ({error})")
                continue

            accepted += 1
            actual = invoice.model_dump(mode="json")
            matches = 0

            for field, expected_value in EXPECTED.items():
                if actual[field] == expected_value:
                    field_matches[field] += 1
                    matches += 1

            print(f"{name}: {matches}/{len(EXPECTED)} exact matches")

        write_pdf(pdf_path, INVALID_TOTAL)

        try:
            extract_invoice(read_pdf_text(pdf_path))
        except ValidationError as error:
            blocked_bad_total = any(
                "Total mismatch" in issue["msg"] for issue in error.errors()
            )
        else:
            blocked_bad_total = False

    case_count = len(VALID_CASES)
    total_matches = sum(field_matches.values())
    total_fields = case_count * len(EXPECTED)

    print(f"\nValid invoices accepted: {accepted}/{case_count}")
    for field, matches in field_matches.items():
        print(f"{field}: {matches}/{case_count}")

    print(
        f"Overall field accuracy: {total_matches}/{total_fields} "
        f"({total_matches / total_fields:.1%})"
    )
    print(f"Incorrect total rejected: {'PASS' if blocked_bad_total else 'FAIL'}")


if __name__ == "__main__":
    main()