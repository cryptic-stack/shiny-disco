"""Authentication service for OIDC and session management."""

from datetime import datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.database import Role, User, UserRole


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
        """Get or create user from OIDC claims."""
        # Try to get existing user
        stmt = select(User).where(User.oidc_sub == oidc_sub)
        result = await self.db.execute(stmt)
        user = result.scalar_one_or_none()

        if user:
            # Update last login
            user.last_login_at = datetime.utcnow()
            await self.db.commit()
            return user

        # Create new user
        user = User(
            oidc_sub=oidc_sub,
            email=email,
            display_name=display_name,
            last_login_at=datetime.utcnow(),
        )
        self.db.add(user)
        await self.db.flush()

        # Assign roles from groups
        if groups:
            await self._assign_roles_from_groups(user, groups)

        await self.db.commit()
        return user

    async def _assign_roles_from_groups(
        self, user: User, groups: list[str]
    ) -> None:
        """Assign roles to user based on OIDC groups."""
        # Get all roles
        stmt = select(Role)
        result = await self.db.execute(stmt)
        all_roles = result.scalars().all()
        role_map = {role.name: role for role in all_roles}

        # Assign roles based on group membership
        for group in groups:
            if group in role_map:
                role = role_map[group]
                user_role = UserRole(user_id=user.id, role_id=role.id)
                self.db.add(user_role)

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

    async def has_role(self, user_id: int, role_name: str) -> bool:
        """Check if user has a specific role."""
        stmt = (
            select(Role)
            .join(UserRole)
            .where((UserRole.user_id == user_id) & (Role.name == role_name))
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none() is not None
