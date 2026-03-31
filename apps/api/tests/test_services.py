"""Unit tests for service layer."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from datetime import datetime

from src.models.database import Base, User, Role, UserRole, AuditEvent
from src.services.auth_service import AuthService
from src.services.audit_service import AuditService
from src.config.settings import settings


TEST_DATABASE_URL = f"postgresql+asyncpg://{settings.postgres_user}:{settings.postgres_password}@{settings.postgres_host}:{settings.postgres_port}/test_cyber_range"


@pytest.fixture
async def db_session():
    """Create test database session."""
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as session:
        # Create test roles
        for role_name in ["admin", "instructor", "student"]:
            role = Role(name=role_name)
            session.add(role)
        await session.commit()
    
    async with async_session() as session:
        yield session
    
    await engine.dispose()


class TestAuthService:
    """Auth service tests."""
    
    @pytest.mark.asyncio
    async def test_get_or_create_user_new(self, db_session):
        """Test creating a new user."""
        service = AuthService(db_session)
        
        user = await service.get_or_create_user(
            oidc_sub="new-user-123",
            email="newuser@example.com",
            display_name="New User",
            groups=["student"],
        )
        
        assert user.oidc_sub == "new-user-123"
        assert user.email == "newuser@example.com"
        assert user.is_active is True
    
    @pytest.mark.asyncio
    async def test_get_or_create_user_existing(self, db_session):
        """Test retrieving existing user."""
        service = AuthService(db_session)
        
        # Create user first time
        user1 = await service.get_or_create_user(
            oidc_sub="existing-user-123",
            email="existing@example.com",
            display_name="Existing User",
        )
        first_id = user1.id
        
        # Retrieve same user second time
        user2 = await service.get_or_create_user(
            oidc_sub="existing-user-123",
            email="existing@example.com",
            display_name="Existing User",
        )
        
        assert user2.id == first_id
        assert user2.email == "existing@example.com"
    
    @pytest.mark.asyncio
    async def test_sync_user_roles_admin(self, db_session):
        """Test admin role mapping."""
        service = AuthService(db_session)
        
        # Create user
        user = User(
            oidc_sub="role-test-123",
            email="roletest@example.com",
            display_name="Role Test",
        )
        db_session.add(user)
        await db_session.flush()
        
        # Sync with admin group
        roles = await service.sync_user_roles(
            user,
            [settings.role_map_admin],
        )
        
        assert len(roles) == 1
        assert roles[0].name == "admin"
    
    @pytest.mark.asyncio
    async def test_has_role(self, db_session):
        """Test role checking."""
        service = AuthService(db_session)
        
        # Create user with admin role
        from sqlalchemy import select
        result = await db_session.execute(select(Role).where(Role.name == "admin"))
        admin_role = result.scalar_one()
        
        user = User(
            oidc_sub="has-role-test-123",
            email="hasroletest@example.com",
            display_name="Has Role Test",
        )
        db_session.add(user)
        await db_session.flush()
        
        user_role = UserRole(user_id=user.id, role_id=admin_role.id)
        db_session.add(user_role)
        await db_session.commit()
        
        # Test role checking
        has_admin = await service.has_role(user.id, "admin")
        has_student = await service.has_role(user.id, "student")
        
        assert has_admin is True
        assert has_student is False


class TestAuditService:
    """Audit service tests."""
    
    @pytest.mark.asyncio
    async def test_log_event(self, db_session):
        """Test audit event logging."""
        service = AuditService(db_session)
        
        await service.log_event(
            actor_user_id=1,
            event_type="test_event",
            target_type="test",
            target_id=1,
            metadata={"test": "data"},
        )
        
        # Verify event was created
        from sqlalchemy import select
        result = await db_session.execute(select(AuditEvent))
        events = result.scalars().all()
        
        assert len(events) >= 1
        assert events[-1].event_type == "test_event"
        assert events[-1].actor_user_id == 1
    
    @pytest.mark.asyncio
    async def test_log_event_without_actor(self, db_session):
        """Test logging event without actor (e.g., system events)."""
        service = AuditService(db_session)
        
        await service.log_event(
            event_type="system_event",
            target_type="infrastructure",
            metadata={"system": "test"},
        )
        
        from sqlalchemy import select
        result = await db_session.execute(select(AuditEvent))
        events = result.scalars().all()
        
        assert len(events) >= 1
        # System events should have null actor_user_id
        assert events[-1].actor_user_id is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
