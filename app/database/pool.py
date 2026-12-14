"""Psycopg 3 connection pool. Opened in the application lifespan, closed on shutdown."""

from __future__ import annotations

import logging

from psycopg_pool import ConnectionPool

from app.core.config import Settings

logger = logging.getLogger("app.database")

_pool: ConnectionPool | None = None


def init_pool(settings: Settings) -> ConnectionPool:
    """Create the process-wide pool and confirm the database accepts a query."""
    global _pool
    if _pool is not None:
        return _pool

    pool = ConnectionPool(
        conninfo=settings.database_url,
        min_size=settings.db_pool_min,
        max_size=settings.db_pool_max,
        timeout=settings.db_pool_timeout,
        open=False,
        name="ngo-api",
        check=ConnectionPool.check_connection,
        kwargs={
            "autocommit": False,
            "connect_timeout": 5,
            "application_name": "ngo-donation-api",
        },
    )
    try:
        pool.open()
        pool.wait(timeout=settings.db_pool_timeout)
        with pool.connection() as conn:
            row = conn.execute("SELECT 1").fetchone()
            conn.rollback()
        if row is None or row[0] != 1:
            raise RuntimeError("Database ping failed")
    except Exception:
        pool.close()
        raise

    _pool = pool
    logger.info(
        "database pool ready min_size=%s max_size=%s",
        settings.db_pool_min,
        settings.db_pool_max,
    )
    return _pool


def get_pool() -> ConnectionPool:
    """Return the open pool. Raises if the application has not started it."""
    if _pool is None:
        raise RuntimeError("Database pool is not initialized")
    return _pool


def close_pool() -> None:
    """Close the pool and wait briefly for borrowed connections to return."""
    global _pool
    pool = _pool
    _pool = None
    if pool is not None:
        pool.close(timeout=5)
        logger.info("database pool closed")
