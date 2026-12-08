from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from groq import APIError

from app.services.field_extractor import extract_invoice
from app.services.llm_extractor import extract_invoice_with_llm
from app.services.pdf_reader import read_pdf_text
from scripts.demo_llm_extraction import INVOICE_TEXT
from scripts.evaluate_extraction import EXPECTED, VALID_CASES, write_pdf


CASES = {
    **VALID_CASES,
    "Split-line labels": INVOICE_TEXT.replace(
        "INV-LLM-01", EXPECTED["invoice_number"]
    ),
}

EXTRACTORS = {
    "Rules": extract_invoice,
    "Groq": extract_invoice_with_llm,
}

MONEY_FIELDS = {"subtotal", "tax", "total"}


def count_matches(text, extractor):
    try:
        invoice = extractor(text)
    except ValueError:
        return 0

    actual = invoice.model_dump(mode="json")
    matches = 0

    for field, expected in EXPECTED.items():
        actual_value = actual[field]

        if field in MONEY_FIELDS:
            matches += Decimal(actual_value) == Decimal(expected)
        else:
            matches += actual_value == expected

    return matches


def main():
    totals = dict.fromkeys(EXTRACTORS, 0)
    fields_per_invoice = len(EXPECTED)

    with TemporaryDirectory() as directory:
        for index, (name, invoice_text) in enumerate(CASES.items(), start=1):
            pdf_path = Path(directory) / f"invoice_{index}.pdf"
            write_pdf(pdf_path, invoice_text)
            text = read_pdf_text(pdf_path)

            print(f"\n{name}")
            for method, extractor in EXTRACTORS.items():
                matches = count_matches(text, extractor)
                totals[method] += matches
                print(f"  {method}: {matches}/{fields_per_invoice}")

    total_fields = len(CASES) * fields_per_invoice
    print("\nOverall field accuracy")
    for method, matches in totals.items():
        print(f"  {method}: {matches}/{total_fields} ({matches / total_fields:.1%})")


if __name__ == "__main__":
    try:
        main()
    except APIError as error:
        raise SystemExit(
            f"Benchmark stopped because Groq could not complete a request "
            f"({type(error).__name__}). Rerun before recording results."
        ) from None