"""/books — the catalogue.

Reading is open. Anything that changes the catalogue goes through
`require_librarian`.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app import repository
from backend.app.auth import require_librarian
from backend.app.db import get_db
from backend.app.models import Book
from backend.app.schemas import BookIn, BookOut
from backend.app.services.availability import availability_for, copies_available

router = APIRouter(prefix="/books", tags=["books"])


def as_out(book: Book, copies_free: int) -> BookOut:
    return BookOut(
        id=book.id,
        isbn=book.isbn,
        title=book.title,
        author=book.author,
        total_copies=book.total_copies,
        available=copies_free,
    )


@router.get("", response_model=list[BookOut])
async def list_books(
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
) -> list[BookOut]:
    books = await repository.list_books(db, limit=limit)
    free = await availability_for(db, books)
    return [as_out(book, free.get(book.id, 0)) for book in books]


@router.get("/search", response_model=list[BookOut])
async def search_books(
    q: str = Query(min_length=1, max_length=128),
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
) -> list[BookOut]:
    books = await repository.search_books(db, q, limit=limit)
    free = await availability_for(db, books)
    return [as_out(book, free.get(book.id, 0)) for book in books]


@router.get("/{book_id}", response_model=BookOut)
async def get_book(
    book_id: int, db: AsyncSession = Depends(get_db)
) -> BookOut:
    book = await repository.get_book(db, book_id)
    if book is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="No such book."
        )
    return as_out(book, await copies_available(db, book))


@router.post("", response_model=BookOut, status_code=status.HTTP_201_CREATED)
async def add_book(
    body: BookIn,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(require_librarian),
) -> BookOut:
    book = Book(
        isbn=body.isbn,
        title=body.title,
        author=body.author,
        total_copies=body.total_copies,
    )
    await repository.add(db, book)
    await db.commit()
    return as_out(book, book.total_copies)


@router.patch("/{book_id}", response_model=BookOut)
async def update_copies(
    book_id: int,
    body: BookIn,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(require_librarian),
) -> BookOut:
    book = await repository.get_book(db, book_id)
    if book is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="No such book."
        )

    book.title = body.title
    book.author = body.author
    book.total_copies = body.total_copies
    await db.commit()

    return as_out(book, await copies_available(db, book))


@router.get("/{book_id}/availability")
async def availability_breakdown(
    book_id: int, db: AsyncSession = Depends(get_db)
) -> dict:
    """Owned, out and free for one title, for the shelf display.

    The dashboard was deriving this from the list endpoint, which meant
    it went stale as soon as anything was borrowed.
    """
    book = await repository.get_book(db, book_id)

    on_loan = await repository.count_on_loan(db, book_id)
    free = await copies_available(db, book)

    # Shown as a word rather than a number, because "3 of 5 out" is
    # what the desk says out loud and the shelf display is read from
    # across a room.
    if free == 0:
        state = "all out"
    elif free == book.total_copies:
        state = "all in"
    else:
        state = "some out"

    return {
        "state": state,
        "book_id": book.id,
        "title": book.title,
        "shelf": repository.shelf_label(book),
        "total_copies": book.total_copies,
        "on_loan": on_loan,
        "available": free,
    }
