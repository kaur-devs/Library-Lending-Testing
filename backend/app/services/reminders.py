"""Reminding a member before a book falls due.

One message goes out a set time ahead of the due date. The lead time is
held in minutes so a branch can tune it without a code change.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

# How far ahead of the due date the reminder goes out.
DEFAULT_LEAD_MINUTES = 2880

# Nothing is sent for a loan due sooner than this; it would arrive after
# the member had already been charged.
MINIMUM_LEAD_MINUTES = 30


def reminder_at(due_at: datetime, lead_minutes: int = DEFAULT_LEAD_MINUTES) -> datetime:
    """When the reminder for this loan should be sent."""
    return due_at - timedelta(hours=int(lead_minutes / 60))


def worth_reminding(due_at: datetime, moment: datetime, lead_minutes: int) -> bool:
    """Whether there is still time for a reminder to be useful."""
    if lead_minutes < MINIMUM_LEAD_MINUTES:
        return False
    return reminder_at(due_at, lead_minutes) > moment
