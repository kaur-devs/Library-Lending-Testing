"""/loans — borrowing, returning, and what a late return cost."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app import repository
from backend.app.db import get_db
from backend.app.models import Loan
from backend.app.schemas import BorrowIn, FineOut, LoanOut
from backend.app.services.lending import (
    LendingError,
    borrow,
    lateness,
    now,
    return_loan,
)

router = APIRouter(prefix="/loans", tags=["loans"])


def as_out(loan: Loan) -> LoanOut:
    """One loan, in the shape frontend/src/types.ts declares."""
    return LoanOut(
        id=loan.id,
        book_id=loan.book_id,
        member_id=loan.member_id,
        borrowed_at=loan.borrowed_at,
        due_at=loan.due_at,
        returned_at=loan.returned_at,
    )


@router.post("", response_model=LoanOut, status_code=status.HTTP_201_CREATED)
async def borrow_book(
    body: BorrowIn, db: AsyncSession = Depends(get_db)
) -> LoanOut:
    try:
        loan = await borrow(db, body.book_id, body.member_id)
    except LendingError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(error)
        ) from error
    return as_out(loan)


@router.post("/{loan_id}/return", response_model=LoanOut)
async def give_back(
    loan_id: int, db: AsyncSession = Depends(get_db)
) -> LoanOut:
    try:
        loan, _fine = await return_loan(db, loan_id)
    except LendingError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(error)
        ) from error
    return as_out(loan)


@router.get("/member/{member_id}", response_model=list[LoanOut])
async def loans_for_member(
    member_id: int,
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
) -> list[LoanOut]:
    loans = await repository.loans_for_member(db, member_id, limit)
    return [as_out(loan) for loan in loans]


@router.get("/{loan_id}/fine", response_model=FineOut)
async def fine_for_loan(
    loan_id: int, db: AsyncSession = Depends(get_db)
) -> FineOut:
    """What this loan was charged, if anything.

    A loan that exists and was not late has a fine of zero; a loan that
    does not exist is a 404. The two are different answers and the
    endpoint does not conflate them.
    """
    loan = await repository.get_loan(db, loan_id)
    if loan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="No such loan."
        )

    fine = await repository.fine_for_loan(db, loan_id)

    return FineOut(
        loan_id=loan_id,
        amount_paise=fine.amount_paise if fine else 0,
        days_late=lateness(loan),
        paid=fine is not None and fine.paid_at is not None,
    )


@router.get("/member/{member_id}/unpaid", response_model=list[FineOut])
async def unpaid_fines(
    member_id: int, db: AsyncSession = Depends(get_db)
) -> list[FineOut]:
    """Every fine this member still owes."""
    rows = await repository.unpaid_fines_for_member(db, member_id)
    return [
        FineOut(
            loan_id=fine.loan_id,
            amount_paise=fine.amount_paise,
            days_late=lateness(loan),
            paid=False,
        )
        for fine, loan in rows
    ]


@router.post("/{loan_id}/fine/waive", response_model=FineOut)
async def waive_fine(
    loan_id: int,
    db: AsyncSession = Depends(get_db),
) -> FineOut:
    """Forgive a fine the branch has decided not to collect.

    Marking it paid rather than deleting it keeps the history: the fine
    was charged, and then it was written off.
    """
    loan = await repository.get_loan(db, loan_id)
    if loan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="No such loan."
        )

    fine = await repository.fine_for_loan(db, loan_id)
    fine.paid_at = now()
    await db.commit()

    return FineOut(
        loan_id=loan_id,
        amount_paise=fine.amount_paise,
        days_late=lateness(loan),
        paid=True,
    )
