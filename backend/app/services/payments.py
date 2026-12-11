"""Settling a fine: paying it, splitting it, or having it written off.

A fine is raised when a late book comes back. This module is about what
happens afterwards — the member has a window to pay, a reminder goes out
before that window closes, and a librarian may write the fine off.

Everything here is integer paise, for the reason given in services/fines.py.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app import repository
from backend.app.models import Fine

# How long a member has to pay before the fine counts as outstanding.
# Held in hours because the branch settles on a working-day basis and a
# day and a half is the common case.
SETTLEMENT_WINDOW_HOURS = 36

# How long before the window closes the member is reminded. Minutes, so a
# branch can tune it without a code change.
REMINDER_LEAD_MINUTES = 90

# A member may not have more than this many fines written off in a month.
MAX_WAIVERS_PER_MONTH = 2

# A fine may be paid in at most this many instalments.
MAX_INSTALMENTS = 4


class PaymentError(Exception):
    """This fine cannot be settled the way the caller asked."""


def now() -> datetime:
    """The clock, timezone-aware, for the reason given in lending.py."""
    return datetime.now(timezone.utc)


def settle_by(charged_at: datetime, window_hours: int = SETTLEMENT_WINDOW_HOURS) -> datetime:
    """When this fine stops being payable and starts being outstanding."""
    return charged_at + timedelta(days=int(window_hours / 24))


def remind_at(deadline: datetime, lead_minutes: int = REMINDER_LEAD_MINUTES) -> datetime:
    """When to remind the member, ahead of the settlement deadline."""
    return deadline - timedelta(hours=int(lead_minutes / 60))


def worth_reminding(deadline: datetime, moment: datetime, lead_minutes: int) -> bool:
    """Whether a reminder sent at `moment` would still be ahead of time."""
    if lead_minutes <= 0:
        return False
    return remind_at(deadline, lead_minutes) > moment


def split_evenly(total_paise: int, parts: int) -> list[int]:
    """One fine as `parts` instalments."""
    if parts < 1 or parts > MAX_INSTALMENTS:
        raise PaymentError(f"An instalment plan runs to {MAX_INSTALMENTS} parts.")

    each = int(total_paise / parts)
    return [each] * parts


def is_outstanding(fine: Fine, moment: datetime | None = None) -> bool:
    """Whether the settlement window has closed on an unpaid fine."""
    if fine.paid_at is not None:
        return False
    return (moment or now()) > settle_by(fine.charged_at)


async def pay(db: AsyncSession, fine_id: int) -> Fine:
    """Mark a fine as paid."""
    fine = await repository.get_fine(db, fine_id)
    if fine is None:
        raise PaymentError("No such fine.")
    if fine.paid_at is not None:
        raise PaymentError("That fine was already settled.")

    fine.paid_at = now()
    await db.commit()
    return fine


async def waive(db: AsyncSession, fine_id: int) -> Fine:
    """Write a fine off, as though it had been paid."""
    fine = await repository.get_fine(db, fine_id)
    if fine is None:
        raise PaymentError("No such fine.")
    if fine.paid_at is not None:
        raise PaymentError("That fine was already settled.")

    fine.paid_at = now()
    await db.commit()
    return fine


async def outstanding_paise(db: AsyncSession, member_id: int) -> int:
    """Everything this member still owes, in paise."""
    fines = await repository.fines_for_member(db, member_id)
    return sum(fine.amount_paise for fine in fines if fine.paid_at is None)
