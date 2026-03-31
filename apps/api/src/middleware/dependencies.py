"""Dependency injection for routes."""

from typing import AsyncGenerator

from fastapi import Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.database import async_session_maker
from src.services.audit_service import AuditService
from src.services.auth_service import AuthService
from src.services.netbird_service import NetBirdService


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Get database session."""
    async with async_session_maker() as session:
        yield session


async def get_auth_service(
    db: AsyncSession = Depends(get_db_session),
) -> AuthService:
    """Get auth service."""
    return AuthService(db)


async def get_audit_service(
    db: AsyncSession = Depends(get_db_session),
) -> AuditService:
    """Get audit service."""
    return AuditService(db)


async def get_netbird_service() -> NetBirdService:
    """Get NetBird service."""
    return NetBirdService()
