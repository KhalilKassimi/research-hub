"""Async Postgres (Supabase) access. The app still runs without a database:
caching is then skipped and /health reports db: down."""
import logging
from typing import AsyncIterator, Optional

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from app.config import settings
from app.models import Base

log = logging.getLogger("db")

engine: Optional[AsyncEngine] = None
SessionLocal: Optional[async_sessionmaker] = None


def _async_url(url: str) -> str:
    for prefix in ("postgresql://", "postgres://"):
        if url.startswith(prefix):
            return "postgresql+asyncpg://" + url[len(prefix):]
    return url


async def init_db() -> None:
    global engine, SessionLocal
    if not settings.supabase_db_url:
        log.warning("SUPABASE_DB_URL not set: running without cache")
        return
    engine = create_async_engine(
        _async_url(settings.supabase_db_url),
        pool_pre_ping=True,
        # Supabase's pooler (pgbouncer, transaction mode) does not support prepared statements.
        connect_args={"statement_cache_size": 0},
    )
    SessionLocal = async_sessionmaker(engine, expire_on_commit=False)
    try:
        async with engine.begin() as conn:
            try:
                await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            except Exception as exc:  # extension may need dashboard enablement
                log.warning("could not enable pgvector: %s", exc)
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    except Exception as exc:
        log.error("database unavailable: %s", exc)


async def db_ok() -> bool:
    if engine is None:
        return False
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


async def get_session() -> AsyncIterator[Optional[AsyncSession]]:
    if SessionLocal is None:
        yield None
        return
    async with SessionLocal() as session:
        yield session
