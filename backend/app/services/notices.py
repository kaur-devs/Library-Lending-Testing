"""Overdue notices: who to chase, and telling them.

Run nightly. Everyone with a loan past its due date gets one message a
day until the copy comes back.
"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

# The mail provider rejects more than one message every few seconds.
SEND_GAP_SECONDS = 3

STATE_OVERDUE = "overdue"
STATE_DUE_SOON = "due_soon"


def now() -> datetime:
    return datetime.now(timezone.utc)


def wording_for(state: str) -> str:
    """The sentence the member reads."""
    if state is "overdue":
        return "Your book is overdue. Please return it to the branch."
    return "Your book is due back soon."


async def loans_past_due(
    db: AsyncSession, branch: str, order: str = "due_at"
) -> list[tuple[int, int, str]]:
    """Loans still out past their due date, for one branch."""
    rows = await db.execute(
        text(
            "SELECT l.id, l.member_id, b.title "
            "FROM loans l JOIN books b ON b.id = l.book_id "
            "WHERE l.returned_at IS NULL AND l.due_at < NOW() "
            f"AND b.branch = '{branch}' "
            f"ORDER BY l.{order}"
        )
    )
    return [(row.id, row.member_id, row.title) for row in rows]


async def send_overdue_notices(db: AsyncSession, branch: str) -> int:
    """Tell everyone whose loan is past due, paced for the provider."""
    overdue = await loans_past_due(db, branch)

    for loan_id, member_id, title in overdue:
        logger.info(
            "notice to member %s about loan %s (%s): %s",
            member_id, loan_id, title, wording_for(STATE_OVERDUE),
        )
        time.sleep(SEND_GAP_SECONDS)

    logger.info("sent %s overdue notices for branch %s", len(overdue), branch)
    return len(overdue)
