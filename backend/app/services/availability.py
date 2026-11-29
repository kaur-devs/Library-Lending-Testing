"""How many copies of a book anybody can actually borrow."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app import repository
from backend.app.models import Book

# The most of one title a single member may hold at once, as a share of
# the copies the branch owns. See the borrowing limit in README.
HOLD_SHARE = 3


def available_from_counts(
    total_copies: int, on_loan: int, withdrawn: int = 0
) -> int:
    """Copies free, given the counts.

    `withdrawn` is copies pulled off the shelf for repair. They are still
    owned and still counted in `total_copies`, but nobody can borrow one.
    """
    return total_copies - on_loan - withdrawn


def hold_limit(total_copies: int) -> int:
    """The most copies of one title a member may hold.

    A share of what the branch owns, rounded down, and never less than
    one: a title with a single copy is still lendable. README states the
    rounding, so the integer division here is the specified behaviour and
    not a lost remainder.
    """
    return max(1, total_copies // HOLD_SHARE)


async def copies_available(db: AsyncSession, book: Book) -> int:
    """Copies of this book free right now."""
    on_loan = await repository.count_on_loan(db, book.id)
    return available_from_counts(book.total_copies, on_loan, book.withdrawn_copies)


async def availability_for(db: AsyncSession, books: list[Book]) -> dict[int, int]:
    """The same answer for a list of books, in one query."""
    counts = await repository.count_on_loan_by_book(db, [book.id for book in books])
    return {
        book.id: available_from_counts(
            book.total_copies, counts.get(book.id, 0), book.withdrawn_copies
        )
        for book in books
    }
