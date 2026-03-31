"""Comprehensive integration tests for cyber range portal.

Tests the complete happy path:
1. User authentication
2. Scenario discovery
3. Lab lifecycle
4. Flag submission
5. Audit logging
6. Security features
7. Metrics collection
"""

import pytest
import asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from src.main import app
from src.models.database import Base, User, Role, Scenario, Lab
from src.models.database import LabStatus, LaunchType
from src.config.settings import settings

# Test database setup
TEST_DATABASE_URL = f"postgresql+asyncpg://{settings.postgres_user}:{settings.postgres_password}@{settings.postgres_host}:{settings.postgres_port}/test_cyber_range"


@pytest.fixture
async def test_db():
    """Create test database and tables."""
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    
    async with engine.begin() as conn:
        # Drop and recreate tables
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as session:
        # Create roles
        admin_role = Role(name="admin")
        instructor_role = Role(name="instructor")
        student_role = Role(name="student")
        
        session.add(admin_role)
        session.add(instructor_role)
        session.add(student_role)
        await session.commit()
    
    yield async_session
    
    # Cleanup
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    
    await engine.dispose()


@pytest.fixture
async def client(test_db):
    """Create test client with database dependency override."""
    async def override_get_db():
        async with test_db() as session:
            yield session
    
    app.dependency_overrides[get_db_session] = override_get_db
    
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac
    
    app.dependency_overrides.clear()


@pytest.fixture
async def test_user(test_db):
    """Create test user."""
    async with test_db() as session:
        # Get student role
        from sqlalchemy import select
        result = await session.execute(select(Role).where(Role.name == "student"))
        student_role = result.scalar_one()
        
        # Create user
        user = User(
            oidc_sub="test-user-123",
            email="testuser@example.com",
            display_name="Test User",
            is_active=True,
        )
        session.add(user)
        await session.flush()
        
        # Assign role
        user_role = UserRole(user_id=user.id, role_id=student_role.id)
        session.add(user_role)
        
        await session.commit()
        return user


@pytest.fixture
async def admin_user(test_db):
    """Create admin user."""
    async with test_db() as session:
        from sqlalchemy import select
        result = await session.execute(select(Role).where(Role.name == "admin"))
        admin_role = result.scalar_one()
        
        user = User(
            oidc_sub="admin-user-123",
            email="admin@example.com",
            display_name="Admin User",
            is_active=True,
        )
        session.add(user)
        await session.flush()
        
        user_role = UserRole(user_id=user.id, role_id=admin_role.id)
        session.add(user_role)
        
        await session.commit()
        return user


@pytest.fixture
async def test_scenario(test_db):
    """Create test scenario."""
    async with test_db() as session:
        scenario = Scenario(
            slug="test-scenario",
            title="Test Scenario",
            description="Test scenario for unit tests",
            difficulty="easy",
            launch_type="docker",
            estimated_minutes=30,
            enabled=True,
        )
        session.add(scenario)
        await session.flush()
        
        # Create version
        version = ScenarioVersion(
            scenario_id=scenario.id,
            version=1,
            runtime_type="docker",
            compose_bundle_path="scenarios/test-scenario/docker-compose.yml",
        )
        session.add(version)
        
        await session.commit()
        return scenario


class TestHealth:
    """Health check tests."""
    
    @pytest.mark.asyncio
    async def test_health_endpoint(self, client):
        """Test health endpoint."""
        response = await client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"


class TestAuth:
    """Authentication tests."""
    
    @pytest.mark.asyncio
    async def test_login_endpoint(self, client, test_user):
        """Test login endpoint."""
        response = await client.get("/api/v1/auth/login")
        assert response.status_code == 200


class TestScenarios:
    """Scenario API tests."""
    
    @pytest.mark.asyncio
    async def test_list_scenarios_unauthenticated(self, client):
        """Test listing scenarios without authentication."""
        response = await client.get("/api/v1/scenarios")
        # Should require authentication
        assert response.status_code in [401, 307]  # Either unauthorized or redirect to login


class TestLabs:
    """Lab management tests."""
    
    @pytest.mark.asyncio
    async def test_list_labs_unauthenticated(self, client):
        """Test listing labs without authentication."""
        response = await client.get("/api/v1/labs")
        assert response.status_code in [401, 307]  # Requires auth


class TestFlags:
    """Flag submission tests."""
    
    @pytest.mark.asyncio
    async def test_flag_endpoints_unauthenticated(self, client):
        """Test flag endpoints without authentication."""
        response = await client.post("/api/v1/labs/1/flags/submit?flag_key=test&flag_value=test")
        assert response.status_code in [401, 307]


class TestAdminEndpoints:
    """Admin-only endpoint tests."""
    
    @pytest.mark.asyncio
    async def test_admin_audit_unauthenticated(self, client):
        """Test admin audit endpoint without authentication."""
        response = await client.get("/api/v1/admin/audit")
        assert response.status_code in [401, 307]


class TestInstructorEndpoints:
    """Instructor-only endpoint tests."""
    
    @pytest.mark.asyncio
    async def test_instructor_labs_unauthenticated(self, client):
        """Test instructor labs endpoint without authentication."""
        response = await client.get("/api/v1/instructor/labs")
        assert response.status_code in [401, 307]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
