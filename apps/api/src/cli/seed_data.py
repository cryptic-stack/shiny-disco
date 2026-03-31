"""CLI utilities for database seeding and management."""

import asyncio
from datetime import datetime

import click
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine

from src.config.settings import settings
from src.db.database import Base, async_session_maker
from src.models.database import Role, Scenario, ScenarioVersion, LaunchType


async def create_default_roles():
    """Create default roles."""
    async with async_session_maker() as session:
        # Check if roles exist
        result = await session.execute(select(Role))
        existing = result.scalars().all()

        if existing:
            print(f"Roles already exist: {[r.name for r in existing]}")
            return

        roles = [
            Role(name="admin", description="Administrator"),
            Role(name="instructor", description="Instructor/Lab Manager"),
            Role(name="student", description="Student/Lab User"),
        ]
        session.add_all(roles)
        await session.commit()
        print(f"Created roles: {[r.name for r in roles]}")


async def create_sample_scenario():
    """Create sample web CTF scenario."""
    async with async_session_maker() as session:
        # Check if scenario exists
        result = await session.execute(
            select(Scenario).where(Scenario.slug == "sample-web-ctf")
        )
        existing = result.scalar_one_or_none()

        if existing:
            print(f"Sample scenario already exists: {existing.title}")
            return

        scenario = Scenario(
            slug="sample-web-ctf",
            title="Vulnerable Web Application CTF",
            description="Find and exploit vulnerabilities in a simple web application",
            difficulty="beginner",
            launch_type=LaunchType.DOCKER,
            estimated_minutes=60,
            enabled=True,
        )
        session.add(scenario)
        await session.flush()

        # Create version
        version = ScenarioVersion(
            scenario_id=scenario.id,
            version=1,
            runtime_type="docker",
            compose_bundle_path="scenarios/sample-web-ctf/docker-compose.yml",
            netbird_policy_template="default-student-access",
        )
        session.add(version)
        await session.commit()

        print(f"Created scenario: {scenario.title}")


async def seed_database():
    """Seed database with initial data."""
    print("Seeding database...")
    await create_default_roles()
    await create_sample_scenario()
    print("Database seeding complete!")


@click.group()
def cli():
    """Database CLI utilities."""
    pass


@cli.command()
def seed():
    """Seed database with initial data."""
    asyncio.run(seed_database())


@cli.command()
def create_migration():
    """Create new database migration."""
    click.echo("Use: alembic revision --autogenerate -m '<message>'")


if __name__ == "__main__":
    cli()
