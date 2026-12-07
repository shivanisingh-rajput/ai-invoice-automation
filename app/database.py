import sqlite3
from contextlib import closing
from pathlib import Path

from app.schemas import Invoice
from typing import TypedDict

DATABASE_PATH = Path(__file__).resolve().parents[1] / "invoices.db"


def initialize_database() -> None:
    with closing(sqlite3.connect(DATABASE_PATH)) as connection, connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS invoices (
                id INTEGER PRIMARY KEY,
                vendor_key TEXT NOT NULL,
                invoice_number_key TEXT NOT NULL,
                invoice_json TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending_review',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE (vendor_key, invoice_number_key)
            )
            """
        )


def save_invoice(invoice: Invoice) -> bool:
    vendor_key = " ".join(invoice.vendor.split()).casefold()
    invoice_number_key = invoice.invoice_number.strip().casefold()

    with closing(sqlite3.connect(DATABASE_PATH)) as connection, connection:
        cursor = connection.execute(
            """
            INSERT INTO invoices (vendor_key, invoice_number_key, invoice_json)
            VALUES (?, ?, ?)
            ON CONFLICT (vendor_key, invoice_number_key) DO NOTHING
            """,
            (vendor_key, invoice_number_key, invoice.model_dump_json()),
        )
        return cursor.rowcount == 1
class PendingInvoice(TypedDict):
    id: int
    invoice: Invoice


def list_pending_invoices() -> list[PendingInvoice]:
    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        rows = connection.execute(
            """
            SELECT id, invoice_json
            FROM invoices
            WHERE status = 'pending_review'
            ORDER BY id DESC
            """
        ).fetchall()

    return [
        {"id": invoice_id, "invoice": Invoice.model_validate_json(invoice_json)}
        for invoice_id, invoice_json in rows
    ]


def approve_invoice(invoice_id: int) -> bool:
    with closing(sqlite3.connect(DATABASE_PATH)) as connection, connection:
        cursor = connection.execute(
            """
            UPDATE invoices
            SET status = 'approved'
            WHERE id = ? AND status = 'pending_review'
            """,
            (invoice_id,),
        )
        return cursor.rowcount == 1