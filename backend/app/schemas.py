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
    available: int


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
    amount_paise: int
    days_late: int
    paid: bool


class RenewalIn(BaseModel):
    extra_hours: int = Field(default=72, ge=1, le=336)


class RenewalOut(BaseModel):
    loan_id: int
    book_id: int
    member_id: int
    due_at: datetime
    renewed_until: datetime
    reminder_at: datetime
