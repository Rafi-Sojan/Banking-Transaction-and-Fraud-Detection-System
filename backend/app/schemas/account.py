"""Account contracts."""

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AccountCreate(BaseModel):
    """Administrator-supplied fields for opening a zero-balance account."""

    customer_id: int = Field(gt=0)
    branch_id: int = Field(gt=0)
    account_type: Literal["checking", "savings", "business", "wallet"] = "checking"
    currency_code: str = Field(default="USD", min_length=3, max_length=3, pattern=r"^[A-Z]{3}$")

    @field_validator("currency_code", mode="before")
    @classmethod
    def uppercase_currency(cls, value: str) -> str:
        return value.strip().upper() if isinstance(value, str) else value


class BranchRead(BaseModel):
    branch_id: int
    branch_name: str
    ifsc_code: str


class AccountRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    account_id: int
    customer_id: int
    branch_id: int
    account_number: str
    account_type: str
    balance: Decimal
    currency_code: str
    status: str
    created_at: datetime
    updated_at: datetime
