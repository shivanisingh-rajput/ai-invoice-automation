import argparse
from pathlib import Path

from pydantic import ValidationError

from app.schemas import Invoice
from app.services.pdf_reader import read_pdf_text


LABEL_TO_FIELD = {
    "vendor": "vendor",
    "supplier": "vendor",
    "invoice number": "invoice_number",
    "invoice no": "invoice_number",
    "invoice no.": "invoice_number",
    "invoice date": "invoice_date",
    "currency": "currency",
    "subtotal": "subtotal",
    "tax": "tax",
    "total": "total",
}


def extract_invoice(text: str) -> Invoice:
    fields = {}

    for line in text.splitlines():
        label, separator, value = line.partition(":")
        field_name = LABEL_TO_FIELD.get(label.strip().lower())

        if separator and field_name:
            if field_name in fields:
                raise ValueError(f"Duplicate invoice field: {label.strip()}.")
            fields[field_name] = value.strip()

    return Invoice.model_validate(fields)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract and validate invoice fields.")
    parser.add_argument("pdf_path", type=Path, help="Path to the PDF invoice")
    args = parser.parse_args()

    try:
        invoice = extract_invoice(read_pdf_text(args.pdf_path))
    except ValidationError as error:
        parser.exit(1, f"Invoice validation failed:\n{error}\n")
    except ValueError as error:
        parser.exit(1, f"Invoice extraction failed: {error}\n")

    print(invoice.model_dump_json(indent=2))