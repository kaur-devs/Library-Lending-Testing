"""/books — the catalogue.

Reading is open. Anything that changes the catalogue goes through
`require_librarian`.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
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
        copies_available=copies_free,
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


@router.get("/search/sorted", response_model=list[BookOut])
async def search_sorted(
    q: str = Query(min_length=1, max_length=128),
    sort_by: str = Query(default="title"),
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
) -> list[BookOut]:
    """Search the catalogue, ordered by a column the caller names."""
    books = await repository.search_books_sorted(db, q, sort_by, limit)
    free = await availability_for(db, books)
    return [as_out(book, free.get(book.id, 0)) for book in books]


@router.get("/{book_id}/borrowed-with", response_model=list[dict])
async def borrowed_with(
    book_id: int,
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    """Titles often borrowed alongside this one."""
    pairs = await repository.titles_borrowed_together(db, book_id, limit)
    return [{"title": title, "times": times} for title, times in pairs]


@router.delete("/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
async def withdraw_book(
    book_id: int,
    db: AsyncSession = Depends(get_db),
) -> Response:
    """Take a title out of the catalogue for good."""
    book = await repository.get_book(db, book_id)
    if book is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="No such book."
        )

    await repository.delete_book(db, book)
    await db.commit()

    return Response(status_code=status.HTTP_204_NO_CONTENT)
