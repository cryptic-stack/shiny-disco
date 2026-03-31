"""Test configuration and fixtures."""

import pytest
from httpx import AsyncClient

from src.db.database import Base, async_session_maker, engine
from src.main import app


@pytest.fixture(scope="session")
async def setup_db():
    """Create database tables for testing."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def client(setup_db):
    """Create test client."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client


@pytest.fixture
async def db_session():
    """Create test database session."""
    async with async_session_maker() as session:
        yield session
