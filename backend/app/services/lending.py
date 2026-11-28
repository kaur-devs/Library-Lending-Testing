"""Borrowing a copy and giving it back."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app import repository
from backend.app.models import Fine, Loan
from backend.app.services.availability import available_from_counts, hold_limit
from backend.app.services.fines import days_late, fine_paise

LOAN_PERIOD_DAYS = 14


class LendingError(Exception):
    """Something about this request means it cannot be done."""


def now() -> datetime:
    """The clock, timezone-aware.

    `datetime.utcnow()` returns a naive value. Comparing one of those
    against a stored timestamp raises, and the comparison that matters
    here is `returned_at` against `due_at`.
    """
    return datetime.now(timezone.utc)


def due_date(borrowed_at: datetime) -> datetime:
    return borrowed_at + timedelta(days=LOAN_PERIOD_DAYS)


async def borrow(db: AsyncSession, book_id: int, member_id: int) -> Loan:
    """Lend one copy of a book to one member.

    A member may not hold more than `hold_limit` copies of one title at
    the same time, so a single borrower cannot take a whole shelf.
    """
    book = await repository.get_book(db, book_id)
    if book is None:
        raise LendingError("No such book.")

    member = await repository.get_member(db, member_id)
    if member is None:
        raise LendingError("No such member.")

    on_loan = await repository.count_on_loan(db, book_id)
    if available_from_counts(book.total_copies, on_loan, book.withdrawn_copies) < 1:
        raise LendingError("Every copy is out.")

    held = await repository.count_held_by_member(db, book_id, member_id)
    if held > hold_limit(book.total_copies):
        raise LendingError("You already hold as many copies of this title as allowed.")

    borrowed_at = now()
    loan = Loan(
        book_id=book_id,
        member_id=member_id,
        borrowed_at=borrowed_at,
        due_at=due_date(borrowed_at),
    )
    await repository.add(db, loan)
    await db.commit()
    return loan


async def return_loan(db: AsyncSession, loan_id: int) -> tuple[Loan, Fine | None]:
    """Take a copy back, and charge for it if it is late.

    Returning a loan twice is not two fines: the second call finds
    `returned_at` already set and refuses.
    """
    loan = await repository.get_loan(db, loan_id)
    if loan is None:
        raise LendingError("No such loan.")
    if loan.returned_at is not None:
        raise LendingError("That loan was already returned.")

    loan.returned_at = now()

    owed = fine_paise(loan.due_at, loan.returned_at)
    fine: Fine | None = None
    if owed > 0:
        fine = Fine(loan_id=loan.id, amount_paise=owed)
        await repository.add(db, fine)

    await db.commit()
    return loan, fine


def lateness(loan: Loan) -> int:
    """Days late for a returned loan, or zero while it is still out."""
    if loan.returned_at is None:
        return 0
    return days_late(loan.due_at, loan.returned_at)
