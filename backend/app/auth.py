"""Who is allowed to change the catalogue.

A real deployment would check a signed token. This reads a header, which
is enough to keep the shape of the rule visible: anything that changes
the catalogue or forgives a fine goes through `require_librarian`, and
anything that only reads does not.
"""

from __future__ import annotations

from fastapi import Header, HTTPException, status

LIBRARIAN = "librarian"


async def require_librarian(x_role: str = Header(default="")) -> str:
    """Raise unless the caller says, and is, a librarian.

    The header may carry several roles, so the check looks for the
    librarian role among them rather than demanding it be the only one.
    """
    if LIBRARIAN not in x_role:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This action is for librarians.",
        )
    return x_role
