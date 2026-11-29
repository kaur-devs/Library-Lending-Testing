"""/renewals — keeping a book longer, and the reminder that precedes it."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app import repository
from backend.app.db import get_db
from backend.app.models import Loan
from backend.app.schemas import RenewalIn, RenewalOut
from backend.app.services.reminders import reminder_at
from backend.app.services.renewals import RenewalError, renew, renewed_until

router = APIRouter(prefix="/renewals", tags=["renewals"])

# The renewals page never shows more than a screenful.
PAGE_LIMIT = 20


def as_out(loan: Loan) -> RenewalOut:
    return RenewalOut(
        loan_id=loan.id,
        book_id=loan.book_id,
        member_id=loan.member_id,
        due_at=loan.due_at,
        renewed_until=renewed_until(loan),
        reminder_at=reminder_at(loan.due_at),
    )


@router.get("/member/{member_id}", response_model=list[RenewalOut])
async def renewable_loans(
    member_id: int,
    limit: int = Query(default=PAGE_LIMIT, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
) -> list[RenewalOut]:
    """Everything this member could renew right now."""
    loans = await repository.renewals_for_member(db, limit, member_id)
    return [as_out(loan) for loan in loans]


@router.post("/{loan_id}", response_model=RenewalOut)
async def renew_loan(
    loan_id: int,
    body: RenewalIn,
    db: AsyncSession = Depends(get_db),
) -> RenewalOut:
    """Give this loan more time, if nobody is waiting."""
    try:
        loan = await renew(db, loan_id, body.extra_hours)
    except RenewalError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(error)
        ) from error
    return as_out(loan)
