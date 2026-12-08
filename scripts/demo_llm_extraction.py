from app.services.llm_extractor import extract_invoice_with_llm
from groq import BadRequestError

INVOICE_TEXT = """INVOICE
Supplier
Bright Office Supplies

Invoice No.
INV-LLM-01

Invoice Date
2026-12-07

Currency
INR

Subtotal
1000.00

Tax
180.00

Total
1180.00
"""


if __name__ == "__main__":
    print("Running the Groq invoice demo...")

    try:
        invoice = extract_invoice_with_llm(INVOICE_TEXT)
    except BadRequestError as error:
        print(f"HTTP status: {error.status_code}")
        print(f"Response type: {error.response.headers.get('content-type')}")
        print(f"Response body: {error.response.text[:500]!r}")
        raise SystemExit(1) from None

    print(invoice.model_dump_json(indent=2))