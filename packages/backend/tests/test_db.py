"""Integration test verifying async SQLAlchemy connectivity to real PostgreSQL."""

import os

import pytest
from sqlalchemy import text

from mediflow.platform.db import check_db_health, create_engine


@pytest.mark.asyncio
async def test_postgres_connection_and_pgvector() -> None:
    """Connect to PostgreSQL via DATABASE_URL or testcontainers and verify SELECT 1."""
    database_url = os.environ.get("TEST_DATABASE_URL") or os.environ.get("DATABASE_URL")

    if database_url:
        engine = create_engine(database_url)
        try:
            healthy = await check_db_health(engine)
            if healthy:
                async with engine.connect() as conn:
                    result = await conn.execute(text("SELECT 1"))
                    assert result.scalar_one() == 1
                return
        finally:
            await engine.dispose()

    from testcontainers.postgres import PostgresContainer

    with PostgresContainer("pgvector/pgvector:pg16") as postgres:
        sync_url = postgres.get_connection_url()
        async_url = sync_url.replace("postgresql+psycopg2://", "postgresql+asyncpg://").replace(
            "postgresql://", "postgresql+asyncpg://"
        )
        engine = create_engine(async_url)
        try:
            assert await check_db_health(engine) is True
            async with engine.connect() as conn:
                await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
                result = await conn.execute(
                    text("SELECT extname FROM pg_extension WHERE extname = 'vector'")
                )
                assert result.scalar_one() == "vector"
        finally:
            await engine.dispose()
