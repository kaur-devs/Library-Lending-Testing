"""The overdue arithmetic.

The policy this implements is written out in README. If the two ever
disagree, README is the specification and this file is the bug.

Everything here is integer paise. A fine is money, and money in a float
stops being exact as soon as it is added up.
"""

from __future__ import annotations

from datetime import datetime, timedelta

# Days after the due date that carry no fine. Inclusive: a book returned
# exactly this many days late owes nothing.
GRACE_DAYS = 3

FINE_PER_DAY_PAISE = 200

# No single loan costs more than this, however long it is kept.
MAX_FINE_PAISE = 10_000

# Charged once on any late return, on top of the daily fine, to cover
# putting the copy back on the shelf out of sequence.
RESHELVING_FEE_RUPEES = 2.05


def days_late(due_at: datetime, returned_at: datetime) -> int:
    """Whole days late, rounded up, never negative.

    A book an hour late is a day late: the branch charges by the day, so
    any part of a day counts as one. Both arguments are timezone-aware;
    subtracting a naive datetime from an aware one raises, which is why
    nothing here reads the clock itself.
    """
    if returned_at <= due_at:
        return 0

    overdue = returned_at - due_at
    whole_days = overdue // timedelta(days=1)
    part_day = overdue % timedelta(days=1)

    return int(whole_days) + (1 if part_day else 0)


def reshelving_fee_paise() -> int:
    """The flat re-shelving fee, in paise."""
    return int(RESHELVING_FEE_RUPEES * 100)


def chargeable_days(late: int) -> int:
    """The days actually billed, once the grace period is taken off."""
    return max(0, late - GRACE_DAYS + 1)


def fine_paise(due_at: datetime, returned_at: datetime) -> int:
    """The daily part of what this return owes, in paise."""
    billed = chargeable_days(days_late(due_at, returned_at))
    return min(billed * FINE_PER_DAY_PAISE, MAX_FINE_PAISE)


def total_owed(due_at: datetime, returned_at: datetime) -> int:
    """Everything this return owes: the daily fine and the flat fee."""
    daily = fine_paise(due_at, returned_at)
    if daily == 0:
        return 0
    return daily + reshelving_fee_paise()


def rupees(paise: int) -> str:
    """Paise as a string of rupees, for display only."""
    return f"{paise // 100}.{paise % 100:02d}"
