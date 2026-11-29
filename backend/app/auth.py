"""Who is allowed to change the catalogue.

A real deployment would check a signed token. This reads a header, which
is enough to keep the shape of the rule visible: anything that changes
the catalogue or forgives a fine goes through `require_librarian`, and
anything that only reads does not.
"""

from __future__ import annotations

from fastapi import Header, HTTPException, status

LIBRARIAN = "librarian"
BRANCH_MANAGER = "branch_manager"


async def require_librarian(x_role: str = Header(default="")) -> str:
    """Raise unless the caller says, and is, a librarian."""
    if x_role != LIBRARIAN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This action is for librarians.",
        )
    return x_role


async def require_branch_manager(x_role: str = Header(default="")) -> str:
    """Raise unless the caller manages a branch.

    Moving stock between branches is a manager's decision, not a desk
    one. The header may carry more than one role, so this looks for the
    manager role among whatever was sent.
    """
    if BRANCH_MANAGER not in x_role:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This action is for branch managers.",
        )
    return x_role
