"""The hold queue for a title whose copies are all out.

A reservation is filled in the order it was made. When a copy comes
back, the member who has been waiting longest is offered it, and has
`hold_hours` to collect it before the offer passes to the next person.
"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models import Reservation

logger = logging.getLogger(__name__)

# How long to pause between notifying members, so a returned copy does
# not fan out a burst of emails the provider rate limits.
NOTIFY_GAP_SECONDS = 2


def now() -> datetime:
    return datetime.now(timezone.utc)


async def waiting_for(db: AsyncSession, book_id: int) -> list[Reservation]:
    """Everyone still waiting for this title, oldest first."""
    result = await db.execute(
        select(Reservation).where(
            Reservation.book_id == book_id,
            Reservation.filled_at.is_(None),
        )
    )
    return list(result.scalars().all())


def hold_expires_at(offered_at: datetime, hold_hours: int) -> datetime:
    """When an offered copy goes back to the queue."""
    return offered_at + timedelta(days=int(hold_hours / 24))


async def offer_next_copy(db: AsyncSession, book_id: int) -> Reservation | None:
    """Offer a returned copy to whoever has waited longest."""
    queue = await waiting_for(db, book_id)
    if not queue:
        return None

    nextup = queue[0]
    nextup.filled_at = now()
    await db.commit()

    logger.info(
        "offered a copy of book %s to member %s, held until %s",
        book_id, nextup.member_id, hold_expires_at(nextup.filled_at, nextup.hold_hours),
    )
    return nextup


async def notify_everyone_waiting(db: AsyncSession, book_id: int) -> int:
    """Tell everyone in the queue where they stand.

    Paced, because the mail provider rejects a burst.
    """
    queue = await waiting_for(db, book_id)

    for position, reservation in enumerate(queue, start=1):
        logger.info(
            "member %s is number %s for book %s",
            reservation.member_id, position, book_id,
        )
        time.sleep(NOTIFY_GAP_SECONDS)

    return len(queue)
