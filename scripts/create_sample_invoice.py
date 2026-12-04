from pathlib import Path

import pymupdf


SAMPLE_PATH = Path(__file__).resolve().parents[1] / "samples" / "sample_invoice.pdf"

INVOICE_TEXT = """INVOICE
Vendor: Bright Office Supplies
Invoice Number: INV-1001
Invoice Date: 2026-12-02
Currency: INR
Subtotal: 1000.00
Tax: 180.00
Total: 1180.00
"""


if __name__ == "__main__":
    SAMPLE_PATH.parent.mkdir(parents=True, exist_ok=True)

    with pymupdf.open() as document:
        page = document.new_page()
        page.insert_text((72, 72), INVOICE_TEXT, fontsize=12)
        document.save(str(SAMPLE_PATH))

    print(f"Created {SAMPLE_PATH}")