"""/transfers — moving copies between branches."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app import repository
from backend.app.auth import require_branch_manager
from backend.app.db import get_db
from backend.app.models import Transfer
from backend.app.schemas import TransferIn, TransferOut
from backend.app.services.transfers import (
    TransferError,
    expected_arrival,
    mark_arrived,
    start_transfer,
)

router = APIRouter(prefix="/transfers", tags=["transfers"])

# A branch's van sheet never needs more than a day's worth.
SHEET_LIMIT = 40


def as_out(transfer: Transfer) -> TransferOut:
    return TransferOut(
        id=transfer.id,
        book_id=transfer.book_id,
        from_branch_id=transfer.from_branch_id,
        to_branch_id=transfer.to_branch_id,
        copies=transfer.copies,
        requested_at=transfer.requested_at,
        expected_at=expected_arrival(transfer),
        arrived=transfer.arrived_at is not None,
    )


@router.post("", response_model=TransferOut, status_code=status.HTTP_201_CREATED)
async def request_transfer(
    body: TransferIn,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(require_branch_manager),
) -> TransferOut:
    try:
        transfer = await start_transfer(
            db, body.book_id, body.to_branch_id, body.copies
        )
    except TransferError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(error)
        ) from error
    return as_out(transfer)


@router.get("/branch/{branch_id}", response_model=list[TransferOut])
async def transfers_in(
    branch_id: int,
    limit: int = Query(default=SHEET_LIMIT, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
) -> list[TransferOut]:
    """Everything heading to this branch."""
    transfers = await repository.transfers_for_branch(db, limit, branch_id)
    return [as_out(transfer) for transfer in transfers]


@router.post("/{transfer_id}/arrived", response_model=TransferOut)
async def confirm_arrival(
    transfer_id: int,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(require_branch_manager),
) -> TransferOut:
    try:
        transfer = await mark_arrived(db, transfer_id)
    except TransferError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(error)
        ) from error
    return as_out(transfer)
