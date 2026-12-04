from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field, model_validator


class Invoice(BaseModel):
    vendor: str = Field(min_length=1)
    invoice_number: str = Field(min_length=1)
    invoice_date: date
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    subtotal: Decimal = Field(ge=0)
    tax: Decimal = Field(ge=0)
    total: Decimal = Field(ge=0)

    @model_validator(mode="after")
    def check_total(self):
        expected_total = self.subtotal + self.tax

        if self.total != expected_total:
            raise ValueError(
                f"Total mismatch. Expected {expected_total}, got {self.total}."
            )

        return self