"""Dependency injection for routes."""

import logging
from typing import AsyncGenerator

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.database import async_session_maker, get_db_session
from src.models.database import User
from src.services.audit_service import AuditService
from src.services.auth_service import AuthService
from src.services.netbird_service import NetBirdService

logger = logging.getLogger(__name__)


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


async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db_session),
) -> User:
    """
    Get current authenticated user from session.

    Raises HTTPException with 401 if not authenticated.
    """
    user_id = request.session.get("user_id")

    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated. Please log in.",
        )

    # Fetch user from database
    from sqlalchemy import select
    
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive.",
        )

    return user


def require_role(role_name: str):
    """
    Dependency factory to require a specific role.

    Usage:
        @app.get("/admin")
        async def admin_view(current_user = Depends(require_role("admin"))):
            ...
    """

    async def role_checker(
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db_session),
    ) -> User:
        auth_service = AuthService(db)
        has_role = await auth_service.has_role(current_user.id, role_name)

        if not has_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"This action requires '{role_name}' role.",
            )

        return current_user

    return role_checker


def require_any_role(role_names: list[str]):
    """
    Dependency factory to require any of the specified roles.

    Usage:
        @app.get("/restricted")
        async def restricted_view(current_user = Depends(require_any_role(["admin", "instructor"]))):
            ...
    """

    async def role_checker(
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db_session),
    ) -> User:
        auth_service = AuthService(db)
        has_role = await auth_service.has_any_role(current_user.id, role_names)

        if not has_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"This action requires one of {role_names} roles.",
            )

        return current_user

    return role_checker
