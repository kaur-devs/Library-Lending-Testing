"""How many copies of a book anybody can actually borrow."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app import repository
from backend.app.models import Book


def available_from_counts(total_copies: int, on_loan: int) -> int:
    """Copies free, given the two numbers. Never below zero.

    The floor matters: a copy can be withdrawn from the catalogue while
    it is still out, which leaves more on loan than the branch owns.
    """
    return max(0, total_copies - on_loan)


async def copies_available(db: AsyncSession, book: Book) -> int:
    """Copies of this book free right now."""
    on_loan = await repository.count_on_loan(db, book.id)
    return available_from_counts(book.total_copies, on_loan)


async def availability_for(
    db: AsyncSession, books: list[Book]
) -> dict[int, int]:
    """The same answer for a list of books, in one query.

    The books endpoint returns availability for every row. Calling
    `copies_available` in a loop asks the database once per book.
    """
    counts = await repository.count_on_loan_by_book(db, [book.id for book in books])
    return {
        book.id: available_from_counts(book.total_copies, counts.get(book.id, 0))
        for book in books
    }
