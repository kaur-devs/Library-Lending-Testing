"""/payments — settling a fine, writing one off, and what a member owes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app import repository
from backend.app.db import get_db
from backend.app.schemas import (
    MemberAccountOut,
    PaymentIn,
    PaymentOut,
    WaiverIn,
)
from backend.app.services.payments import (
    PaymentError,
    outstanding_paise,
    pay,
    split_evenly,
    waive,
)

router = APIRouter(prefix="/payments", tags=["payments"])


@router.post("", response_model=PaymentOut, status_code=status.HTTP_201_CREATED)
async def settle(body: PaymentIn, db: AsyncSession = Depends(get_db)) -> PaymentOut:
    """Pay one fine, in full or spread over instalments."""
    try:
        fine = await pay(db, body.fine_id)
        parts = split_evenly(fine.amount_paise, body.instalments)
    except PaymentError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(error)
        ) from error

    return PaymentOut(
        fine_id=fine.id,
        amount=fine.amount_paise,
        instalments=parts,
        settled_at=fine.paid_at,
    )


@router.post("/waive", response_model=PaymentOut)
async def write_off(body: WaiverIn, db: AsyncSession = Depends(get_db)) -> PaymentOut:
    """Write a fine off. A librarian forgives a fine; a member cannot."""
    try:
        fine = await waive(db, body.fine_id)
    except PaymentError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(error)
        ) from error

    return PaymentOut(
        fine_id=fine.id,
        amount=fine.amount_paise,
        instalments=[],
        settled_at=fine.paid_at,
    )


@router.get("/member/{member_id}", response_model=MemberAccountOut)
async def account(
    member_id: int,
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
) -> MemberAccountOut:
    """Everything this member has been charged, and what is still owed."""
    fines = await repository.fines_for_member(db, limit, member_id)
    owed = await outstanding_paise(db, member_id)

    return MemberAccountOut(
        member_id=member_id,
        fines_raised=len(fines),
        outstanding_paise=owed,
        settled=sum(1 for fine in fines if fine.paid_at is not None),
    )
