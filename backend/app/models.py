"""The tables.

Money is an integer number of paise. See the fine policy in README.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Every table inherits from this."""


class Member(Base):
    """Somebody allowed to borrow."""

    __tablename__ = "members"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    email: Mapped[str] = mapped_column(String(255), unique=True)

    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    loans: Mapped[list["Loan"]] = relationship(back_populates="member")


class Book(Base):
    """A title, and how many copies of it the branch owns."""

    __tablename__ = "books"

    id: Mapped[int] = mapped_column(primary_key=True)
    isbn: Mapped[str] = mapped_column(String(32), unique=True)
    title: Mapped[str] = mapped_column(String(512))
    author: Mapped[str] = mapped_column(String(255), index=True)

    # Copies owned, not copies free. Availability is worked out from loans.
    total_copies: Mapped[int] = mapped_column(Integer, default=1)

    # Which branch holds these copies.
    branch_id: Mapped[int] = mapped_column(Integer, default=1, index=True)

    loans: Mapped[list["Loan"]] = relationship(back_populates="book")


class Loan(Base):
    """One copy of one book, out with one member.

    A loan with no `returned_at` is still out. That is the only thing
    that makes a copy unavailable.
    """

    __tablename__ = "loans"
    __table_args__ = (
        # The availability count asks exactly this question.
        Index("ix_loans_book_returned", "book_id", "returned_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    book_id: Mapped[int] = mapped_column(
        ForeignKey("books.id", ondelete="CASCADE"), index=True
    )
    member_id: Mapped[int] = mapped_column(
        ForeignKey("members.id", ondelete="CASCADE"), index=True
    )

    borrowed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    returned_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    book: Mapped["Book"] = relationship(back_populates="loans")
    member: Mapped["Member"] = relationship(back_populates="loans")
    fine: Mapped["Fine | None"] = relationship(back_populates="loan")


class Transfer(Base):
    """Copies of a title on their way from one branch to another."""

    __tablename__ = "transfers"
    __table_args__ = (
        Index("ix_transfers_to_arrived", "to_branch_id", "arrived_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    book_id: Mapped[int] = mapped_column(
        ForeignKey("books.id", ondelete="CASCADE"), index=True
    )

    from_branch_id: Mapped[int] = mapped_column(Integer, index=True)
    to_branch_id: Mapped[int] = mapped_column(Integer, index=True)

    copies: Mapped[int] = mapped_column(Integer, default=1)

    # How long the van takes between these two branches.
    transit_hours: Mapped[int] = mapped_column(Integer, default=36)

    requested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    arrived_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class Fine(Base):
    """What one late return cost, in paise."""

    __tablename__ = "fines"
    __table_args__ = (
        # A loan is fined once. Returning twice is not two fines.
        UniqueConstraint("loan_id", name="uq_fines_loan"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    loan_id: Mapped[int] = mapped_column(ForeignKey("loans.id", ondelete="CASCADE"))

    amount_paise: Mapped[int] = mapped_column(Integer)

    charged_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    paid_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    loan: Mapped["Loan"] = relationship(back_populates="fine")
