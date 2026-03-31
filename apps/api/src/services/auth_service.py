"""Authentication service for OIDC and session management."""

import logging
from datetime import datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.settings import settings
from src.models.database import Role, User, UserRole

logger = logging.getLogger(__name__)


class AuthService:
    """Authentication service for user management and role mapping."""

    def __init__(self, db: AsyncSession):
        """Initialize auth service."""
        self.db = db

    async def get_or_create_user(
        self,
        oidc_sub: str,
        email: str,
        display_name: str,
        groups: Optional[list[str]] = None,
    ) -> User:
        """
        Get or create user from OIDC claims.
        
        Args:
            oidc_sub: OIDC subject claim (unique user ID)
            email: User email
            display_name: User display name
            groups: List of OIDC groups for role mapping
            
        Returns:
            User object
        """
        # Try to get existing user
        stmt = select(User).where(User.oidc_sub == oidc_sub)
        result = await self.db.execute(stmt)
        user = result.scalar_one_or_none()

        if user:
            # Update last login and potentially email/name
            user.last_login_at = datetime.utcnow()
            if user.email != email:
                user.email = email
            if user.display_name != display_name:
                user.display_name = display_name
            
            self.db.add(user)
            await self.db.flush()
            
            logger.debug(f"Updated existing user: {oidc_sub}")
            return user

        # Create new user
        user = User(
            oidc_sub=oidc_sub,
            email=email,
            display_name=display_name,
            last_login_at=datetime.utcnow(),
            is_active=True,
        )
        self.db.add(user)
        await self.db.flush()

        logger.info(f"Created new user: {oidc_sub} ({email})")
        
        # Sync roles from groups
        if groups:
            await self.sync_user_roles(user, groups)
        else:
            # Assign default student role if no groups specified
            await self.sync_user_roles(user, [])

        await self.db.commit()
        return user

    async def sync_user_roles(
        self,
        user: User,
        oidc_groups: list[str],
    ) -> list[Role]:
        """
        Sync user roles based on OIDC groups and role mapping configuration.
        
        Uses environment variable role mappings:
        - ROLE_MAP_ADMIN (default: "range-admin")
        - ROLE_MAP_INSTRUCTOR (default: "instructor")
        - ROLE_MAP_STUDENT (default: "student")
        
        Args:
            user: User object to sync roles for
            oidc_groups: List of groups from OIDC provider
            
        Returns:
            List of roles assigned to user
        """
        # Build role mapping from settings
        role_mapping = {
            "admin": settings.ROLE_MAP_ADMIN,
            "instructor": settings.ROLE_MAP_INSTRUCTOR,
            "student": settings.ROLE_MAP_STUDENT,
        }

        # Determine which roles user should have based on group membership
        target_roles = []

        for role_name, oidc_group in role_mapping.items():
            if oidc_group in oidc_groups:
                target_roles.append(role_name)

        # Default to student if no role mapping matched
        if not target_roles:
            target_roles.append("student")

        # Get role objects
        result = await self.db.execute(
            select(Role).where(Role.name.in_(target_roles))
        )
        roles = result.scalars().all()

        # Clear existing user roles
        result = await self.db.execute(
            select(UserRole).where(UserRole.user_id == user.id)
        )
        existing_roles = result.scalars().all()
        for user_role in existing_roles:
            await self.db.delete(user_role)

        # Assign new roles
        for role in roles:
            user_role = UserRole(user_id=user.id, role_id=role.id)
            self.db.add(user_role)

        await self.db.flush()

        logger.info(
            f"Synced roles for user {user.oidc_sub}: {[r.name for r in roles]} "
            f"(from groups: {oidc_groups})"
        )

        return roles

    async def update_user_last_login(self, user_id: int) -> None:
        """Update user last login timestamp."""
        stmt = select(User).where(User.id == user_id)
        result = await self.db.execute(stmt)
        user = result.scalar_one()

        user.last_login_at = datetime.utcnow()
        await self.db.commit()

    async def get_user_roles(self, user_id: int) -> list[str]:
        """Get list of role names for a user."""
        stmt = (
            select(Role.name)
            .join(UserRole)
            .where(UserRole.user_id == user_id)
        )
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def get_user_role_objects(self, user_id: int) -> list[Role]:
        """Get role objects for a user."""
        stmt = (
            select(Role)
            .join(UserRole)
            .where(UserRole.user_id == user_id)
        )
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def has_role(self, user_id: int, role_name: str) -> bool:
        """Check if user has a specific role."""
        stmt = (
            select(Role)
            .join(UserRole)
            .where((UserRole.user_id == user_id) & (Role.name == role_name))
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def has_any_role(self, user_id: int, role_names: list[str]) -> bool:
        """Check if user has any of the specified roles."""
        stmt = (
            select(Role)
            .join(UserRole)
            .where((UserRole.user_id == user_id) & (Role.name.in_(role_names)))
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none() is not None
