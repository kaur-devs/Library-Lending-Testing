# Library Lending

A small lending service for a branch library: books with a number of
copies, members who borrow them, and a fine when one comes back late.

## Layout

    backend/app/
      db.py                  engine and session
      models.py              Book, Member, Loan, Fine
      schemas.py             request and response shapes
      auth.py                librarian-only actions
      repository.py          every query lives here
      services/
        availability.py      how many copies are free
        fines.py             the overdue arithmetic
        lending.py           borrowing and returning
      routers/
        books.py             /books
        loans.py             /loans
      main.py
    frontend/src/
      types.ts               the shapes the API returns
      api.ts                 typed client
      components/LoanRow.tsx
      hooks/useLoans.ts

Queries live in `repository.py` and nowhere else. A router asks a service,
a service asks the repository. Nothing in `routers/` builds a query.

## The fine policy

This is the rule the code is meant to implement. If the code and this
section disagree, the code is wrong.

- A loan runs for **14 days** from the day it is borrowed.
- There is a **grace period of 3 days** after the due date. It is
  **inclusive**: a book returned exactly 3 days late carries no fine.
- After the grace period the fine is **200 paise (Rs 2.00) per day late**.
- The fine for one loan is capped at **10000 paise (Rs 100.00)**.
- Lateness is counted in whole days, rounded up: a book one hour late is
  one day late.

So a book returned 3 days late owes nothing, 4 days late owes Rs 2.00,
and 54 or more days late owes the Rs 100.00 cap.

Money is stored and calculated in **paise, as integers**. Nothing in this
codebase holds an amount of money in a float.

## Times

Every timestamp is timezone-aware UTC. `datetime.now(timezone.utc)` is
the only way to read the clock here; `datetime.utcnow()` returns a naive
value and comparing it against a stored timestamp raises.

## Availability

A copy is on loan while its loan has no `returned_at`. Copies available
is `total_copies` minus the number on loan, floored at zero.

A copy withdrawn for repair is still owned and still counted in
`total_copies`, but nobody can borrow it.

## Borrowing limits

One member may hold at most **a third of the copies of any one title** at
the same time, **rounded down**, and never fewer than one. So a title
with 10 copies allows 3 per member, a title with 2 copies allows 1, and a
title with a single copy is still lendable.

Borrowing takes a row lock on the book before it counts, so two people
cannot both be given the last copy.

## Running it

    python -m venv .venv && . .venv/bin/activate
    pip install -r requirements.txt
    uvicorn backend.app.main:app --reload
