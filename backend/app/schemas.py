"""The shapes the API accepts and returns.

`frontend/src/types.ts` mirrors the Out shapes by hand. A field renamed
here has to be renamed there in the same change.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class BookIn(BaseModel):
    isbn: str = Field(min_length=10, max_length=32)
    title: str = Field(min_length=1, max_length=512)
    author: str = Field(min_length=1, max_length=255)
    total_copies: int = Field(default=1, ge=1, le=500)


class BookOut(BaseModel):
    id: int
    isbn: str
    title: str
    author: str
    total_copies: int
    copies_available: int


class BorrowIn(BaseModel):
    book_id: int = Field(ge=1)
    member_id: int = Field(ge=1)


class LoanOut(BaseModel):
    id: int
    book_id: int
    member_id: int
    borrowed_at: datetime
    due_at: datetime
    returned_at: datetime | None = None


class FineOut(BaseModel):
    loan_id: int
    amount: int
    days_late: int
    paid: bool


class PaymentIn(BaseModel):
    """Settling one fine, in full or in instalments."""

    fine_id: int = Field(ge=1)
    instalments: int = Field(default=1, ge=1, le=4)


class PaymentOut(BaseModel):
    fine_id: int
    amount: int
    instalments: list[int]
    settled_at: datetime | None = None


class WaiverIn(BaseModel):
    fine_id: int = Field(ge=1)
    reason: str = Field(min_length=3, max_length=255)


class MemberAccountOut(BaseModel):
    """What one member owes the branch right now."""

    member_id: int
    fines_raised: int
    outstanding_paise: int
    settled: int
