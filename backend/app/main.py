"""The application.

    uvicorn backend.app.main:app --reload
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend.app.db import engine
from backend.app.models import Base
from backend.app.routers import books, loans, transfers

logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create the tables on the way up.

    A real deployment would run migrations. This is a branch library
    with one process, and a schema that fits on a page.
    """
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    logger.info("library lending is up")
    yield
    await engine.dispose()


app = FastAPI(title="Library Lending", version="1.0.0", lifespan=lifespan)

app.include_router(books.router)
app.include_router(loans.router)
app.include_router(transfers.router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
