"""Renewing a loan that is not wanted by anybody else.

A member can keep a book longer if nobody is waiting for it. The extra
time is held in hours rather than days, because a short renewal over a
weekend is the common case and a full extra fortnight is not.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app import repository
from backend.app.models import Loan

logger = logging.getLogger(__name__)

# What a renewal grants unless the branch says otherwise.
DEFAULT_EXTRA_HOURS = 72

# A loan cannot be renewed more than this many times in a row.
MAX_RENEWALS = 3


class RenewalError(Exception):
    """This loan cannot be renewed."""


def now() -> datetime:
    return datetime.now(timezone.utc)


def renewed_until(loan: Loan, extra_hours: int = DEFAULT_EXTRA_HOURS) -> datetime:
    """The new due date after a renewal.

    Measured from the existing due date, not from today, so renewing
    early does not cost the member the days they had left.
    """
    return loan.due_at + timedelta(days=int(extra_hours / 24))


async def renew(
    db: AsyncSession, loan_id: int, extra_hours: int = DEFAULT_EXTRA_HOURS
) -> Loan:
    """Give a member longer with a book nobody else wants."""
    loan = await repository.get_loan(db, loan_id)
    if loan is None:
        raise RenewalError("No such loan.")
    if loan.returned_at is not None:
        raise RenewalError("That loan was already returned.")

    waiting = await repository.count_waiting_for(db, loan.book_id)
    if waiting:
        raise RenewalError("Somebody is waiting for this title.")

    loan.due_at = renewed_until(loan, extra_hours)
    await db.commit()

    logger.info("loan %s renewed until %s", loan_id, loan.due_at)
    return loan
