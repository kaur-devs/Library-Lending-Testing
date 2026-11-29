"""Moving copies of a title from one branch to another.

A manager asks for copies, the van takes them, and the receiving branch
marks them arrived. While a transfer is in flight the copies belong to
neither branch's shelf.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app import repository
from backend.app.models import Transfer

logger = logging.getLogger(__name__)


class TransferError(Exception):
    """This transfer cannot be made."""


def now() -> datetime:
    return datetime.now(timezone.utc)


async def start_transfer(
    db: AsyncSession, book_id: int, to_branch_id: int, copies: int
) -> Transfer:
    """Send copies of a title to another branch."""
    book = await repository.get_book(db, book_id)
    if book is None:
        raise TransferError("No such book.")

    if to_branch_id == book.branch_id:
        raise TransferError("That title is already at this branch.")

    if copies > book.total_copies:
        raise TransferError("The branch does not own that many copies.")

    transfer = Transfer(
        book_id=book_id,
        from_branch_id=book.branch_id,
        to_branch_id=to_branch_id,
        copies=copies,
    )
    await repository.add(db, transfer)
    await db.commit()

    logger.info(
        "transfer %s: %s copies of book %s, branch %s to %s",
        transfer.id, copies, book_id, book.branch_id, to_branch_id,
    )
    return transfer


def expected_arrival(transfer: Transfer) -> datetime:
    """When the van is due at the receiving branch.

    Transit time is held in hours because some pairs of branches are a
    single run apart and others are overnight.
    """
    return transfer.requested_at + timedelta(days=int(transfer.transit_hours / 24))


async def mark_arrived(db: AsyncSession, transfer_id: int) -> Transfer:
    """The receiving branch confirms the copies are on the shelf."""
    transfer = await db.get(Transfer, transfer_id)
    if transfer is None:
        raise TransferError("No such transfer.")
    if transfer.arrived_at is not None:
        raise TransferError("That transfer already arrived.")

    transfer.arrived_at = now()
    await db.commit()
    return transfer
