from dbm import error
from pathlib import Path
from tempfile import TemporaryDirectory

import pymupdf
from fastapi import FastAPI, HTTPException, UploadFile
from pydantic import ValidationError

from app.schemas import Invoice
from app.services.field_extractor import extract_invoice
from app.services.pdf_reader import read_pdf_text

from contextlib import asynccontextmanager
from fastapi.responses import FileResponse
from app.database import (
    PendingInvoice,
    approve_invoice,
    initialize_database,
    list_pending_invoices,
    save_invoice,
)

import os

from fastapi import Form
from groq import APIError

from app.services.llm_extractor import extract_invoice_with_llm
@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_database()
    yield


app = FastAPI(title="AI Invoice Automation", lifespan=lifespan)

HOME_PAGE = Path(__file__).resolve().parent / "web" / "index.html"


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(HOME_PAGE, media_type="text/html")
MAX_PDF_BYTES = 5 * 1024 * 1024
@app.post("/invoices/extract", response_model=Invoice)
def upload_invoice(file: UploadFile, use_groq: bool = Form(False)) -> Invoice:
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=415, detail="Upload a PDF file.")

    contents = file.file.read(MAX_PDF_BYTES + 1)
    if not contents:
        raise HTTPException(status_code=400, detail="The uploaded PDF is empty.")
    if len(contents) > MAX_PDF_BYTES:
        raise HTTPException(status_code=413, detail="The PDF exceeds the 5 MiB limit.")

    try:
        with TemporaryDirectory() as directory:
            pdf_path = Path(directory) / "invoice.pdf"
            pdf_path.write_bytes(contents)
            text = read_pdf_text(pdf_path)
    except (pymupdf.FileDataError, ValueError) as error:
        raise HTTPException(
            status_code=400, detail="The uploaded PDF could not be read."
        ) from error

    if not text:
        raise HTTPException(
            status_code=422, detail="No text could be extracted from the PDF."
        )

    try:
        invoice = extract_invoice(text)
    except ValidationError as error:
        issues = error.errors()
        missing_fields_only = all(issue["type"] == "missing" for issue in issues)

        if not use_groq or not missing_fields_only:
            raise HTTPException(
                status_code=422,
                detail=[
                    {
                        "field": ".".join(str(part) for part in issue["loc"]) or "invoice",
                        "message": issue["msg"],
                    }
                    for issue in issues
                ],
            ) from error

        if not os.getenv("GROQ_API_KEY"):
            raise HTTPException(
                status_code=503,
                detail="Set GROQ_API_KEY in PowerShell and restart the server.",
            ) from error

        try:
            invoice = extract_invoice_with_llm(text)
        except APIError as groq_error:
            raise HTTPException(
                status_code=503, detail="Groq could not complete the extraction."
            ) from groq_error
        except ValueError as extraction_error:
            raise HTTPException(
                status_code=422, detail="Groq did not return a valid invoice."
            ) from extraction_error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    if not save_invoice(invoice):
        raise HTTPException(
            status_code=409,
            detail="An invoice with this vendor and invoice number already exists.",
        )

    return invoice

@app.get("/invoices/pending")
def pending_invoices() -> list[PendingInvoice]:
    return list_pending_invoices()


@app.post("/invoices/{invoice_id}/approve")
def approve_pending_invoice(invoice_id: int) -> dict[str, str]:
    if not approve_invoice(invoice_id):
        raise HTTPException(
            status_code=409,
            detail="This invoice is no longer in the review queue.",
        )

    return {"status": "approved"}