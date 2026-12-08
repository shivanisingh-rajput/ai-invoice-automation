# AI Invoice Automation

This project extracts details from PDF invoices, validates the amounts,
and lets a reviewer approve invoices before exporting them.
## Extraction evaluation

On three synthetic invoice layouts, exact field matches improved from
14/21 (66.7%) to 21/21 (100%) after adding support for alternate vendor
and invoice number labels. The incorrect-total check passed in both runs.


# AI Invoice Automation

A browser-based workflow for extracting data from text-based PDF invoices,
validating totals, detecting duplicate invoices, and exporting approved
records as CSV.

## How it works

1. PyMuPDF reads the embedded text from the uploaded PDF.
2. A rules-based parser extracts the invoice fields. Users can opt in to
   Groq extraction when required fields are missing. If the fallback runs,
   the extracted invoice text is sent to Groq.
3. Pydantic validates the fields and checks the invoice total using Decimal.
4. SQLite stores valid invoices and prevents duplicate vendor/invoice pairs.
5. A reviewer approves pending invoices before they appear in the CSV export.

## Run locally on Windows

From the project folder in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/create_sample_invoice.py
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/ and upload `samples/sample_invoice.pdf`.

The standard demo runs without an API key. To try the optional Groq
fallback, set `GROQ_API_KEY` in the PowerShell session before starting
Uvicorn. Use synthetic invoices when testing the fallback.

## Scope

The current version processes PDFs with embedded text. Scanned invoices
require OCR. The evaluation uses synthetic invoices, so its scores describe
the tested layouts.