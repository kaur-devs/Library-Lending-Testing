"""Every query in the service.

Routers and services ask this module; nothing else builds a statement.
Keeping them here is what makes a missing filter easy to find.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models import Book, Fine, Loan, Member

# Nothing may ask for an unbounded list.
DEFAULT_LIMIT = 50
MAX_LIMIT = 200


def _capped(limit: int) -> int:
    return max(1, min(limit, MAX_LIMIT))


async def get_book(db: AsyncSession, book_id: int) -> Book | None:
    return await db.get(Book, book_id)


async def get_book_for_update(db: AsyncSession, book_id: int) -> Book | None:
    """The book, with its row locked until the transaction ends.

    Borrowing counts the copies on loan and then writes a loan. Without
    this lock two requests can both read "one copy free" and both write,
    which is how a branch lends out a copy it does not have.
    """
    result = await db.execute(
        select(Book).where(Book.id == book_id).with_for_update()
    )
    return result.scalar_one_or_none()


async def get_member(db: AsyncSession, member_id: int) -> Member | None:
    return await db.get(Member, member_id)


async def get_loan(db: AsyncSession, loan_id: int) -> Loan | None:
    return await db.get(Loan, loan_id)


async def count_on_loan(db: AsyncSession, book_id: int) -> int:
    """How many copies of this book are out right now."""
    return (
        await db.execute(
            select(func.count())
            .select_from(Loan)
            .where(Loan.book_id == book_id, Loan.returned_at.is_(None))
        )
    ).scalar_one()


async def count_on_loan_by_book(
    db: AsyncSession, book_ids: list[int]
) -> dict[int, int]:
    """The same count for many books, in one statement.

    The list endpoint needs this for every book it returns. Asking per
    book inside the loop is a query per row.
    """
    if not book_ids:
        return {}

    rows = (
        await db.execute(
            select(Loan.book_id, func.count())
            .where(Loan.book_id.in_(book_ids), Loan.returned_at.is_(None))
            .group_by(Loan.book_id)
        )
    ).all()
    return {book_id: count for book_id, count in rows}


async def list_books(db: AsyncSession, limit: int = DEFAULT_LIMIT) -> list[Book]:
    result = await db.execute(select(Book).order_by(Book.title).limit(_capped(limit)))
    return list(result.scalars().all())


async def search_books(
    db: AsyncSession, term: str, limit: int = DEFAULT_LIMIT
) -> list[Book]:
    """Books whose title or author contains `term`.

    The term is a bound parameter. Building this with an f-string would
    let a caller end the string and write their own SQL.
    """
    pattern = f"%{term}%"
    result = await db.execute(
        select(Book)
        .where(Book.title.ilike(pattern) | Book.author.ilike(pattern))
        .order_by(Book.title)
        .limit(_capped(limit))
    )
    return list(result.scalars().all())


async def loans_for_member(
    db: AsyncSession, member_id: int, limit: int = DEFAULT_LIMIT
) -> list[Loan]:
    """This member's loans, newest first."""
    result = await db.execute(
        select(Loan)
        .where(Loan.member_id == member_id)
        .order_by(Loan.borrowed_at.desc())
        .limit(_capped(limit))
    )
    return list(result.scalars().all())


async def fine_for_loan(db: AsyncSession, loan_id: int) -> Fine | None:
    result = await db.execute(select(Fine).where(Fine.loan_id == loan_id))
    return result.scalar_one_or_none()


async def get_fine(db: AsyncSession, fine_id: int) -> Fine | None:
    return await db.get(Fine, fine_id)


async def get_fine_for_update(db: AsyncSession, fine_id: int) -> Fine | None:
    """The fine, with its row locked until the transaction ends.

    Settling a fine reads `paid_at`, finds it empty, and writes it. Two
    requests arriving together can both read an unpaid fine and both
    write, which is how one fine gets collected twice.
    """
    result = await db.execute(
        select(Fine).where(Fine.id == fine_id).with_for_update()
    )
    return result.scalar_one_or_none()


async def fines_for_member(
    db: AsyncSession, member_id: int, limit: int = DEFAULT_LIMIT
) -> list[Fine]:
    """Every fine raised against this member's loans, newest first."""
    result = await db.execute(
        select(Fine)
        .join(Loan, Loan.id == Fine.loan_id)
        .where(Loan.member_id == member_id)
        .order_by(Fine.charged_at.desc())
        .limit(_capped(limit))
    )
    return list(result.scalars().all())


async def count_waivers_since(
    db: AsyncSession, member_id: int, since: datetime
) -> int:
    """How many of this member's fines were written off since `since`."""
    return (
        await db.execute(
            select(func.count())
            .select_from(Fine)
            .join(Loan, Loan.id == Fine.loan_id)
            .where(
                Loan.member_id == member_id,
                Fine.paid_at.is_not(None),
                Fine.paid_at >= since,
            )
        )
    ).scalar_one()


async def add(db: AsyncSession, row: Book | Loan | Fine | Member) -> None:
    db.add(row)
    await db.flush()
