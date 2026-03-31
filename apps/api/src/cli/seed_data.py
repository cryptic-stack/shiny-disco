"""CLI utilities for database seeding and management."""

import asyncio
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

import click
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine

from src.config.settings import settings
from src.db.database import Base, async_session_maker
from src.models.database import (
    Role,
    Scenario,
    ScenarioVersion,
    LaunchType,
    Flag,
    Hint,
    User,
    ProvisionerType,
)

# Add packages to path for scenario loader
packages_path = Path(__file__).parent.parent.parent / "packages"  # up 3 from cli
if str(packages_path) not in sys.path:
    sys.path.insert(0, str(packages_path))

from common.scenario_loader import ScenarioLoader

logger = logging.getLogger(__name__)


async def create_default_roles():
    """Create default roles."""
    async with async_session_maker() as session:
        # Check if roles exist
        result = await session.execute(select(Role))
        existing = result.scalars().all()

        if existing:
            print(f"ℹ️  Roles already exist: {[r.name for r in existing]}")
            return

        roles = [
            Role(name="admin", description="Administrator with full system access"),
            Role(name="instructor", description="Instructor/Lab Manager"),
            Role(name="student", description="Student/Lab User"),
        ]
        session.add_all(roles)
        await session.commit()
        print(f"✅ Created {len(roles)} roles")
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


async def load_scenarios_from_disk():
    """Load all scenarios from /scenarios directory."""
    scenarios_dir = Path(settings.SCENARIOS_DIR)
    
    if not scenarios_dir.exists():
        print(f"Scenarios directory not found: {scenarios_dir}")
        return
    
    print(f"Loading scenarios from: {scenarios_dir}")
    
    try:
        loader = ScenarioLoader(scenarios_dir)
        bundles = loader.load_all()
    except Exception as e:
        print(f"Failed to load scenarios: {e}")
        return
    
    async with async_session_maker() as session:
        for slug, bundle in bundles.items():
            # Check if scenario exists
            result = await session.execute(
                select(Scenario).where(Scenario.slug == slug)
            )
            existing = result.scalar_one_or_none()
            
            if existing:
                print(f"Scenario already exists: {slug}")
                continue
            
            # Create scenario
            scenario = Scenario(
                slug=bundle.metadata.slug,
                title=bundle.metadata.title,
                description=bundle.metadata.description,
                difficulty=bundle.metadata.difficulty,
                launch_type=LaunchType(bundle.metadata.launch_type),
                estimated_minutes=bundle.metadata.estimated_minutes,
                enabled=bundle.metadata.enabled,
            )
            session.add(scenario)
            await session.flush()
            
            # Create version
            version = ScenarioVersion(
                scenario_id=scenario.id,
                version=bundle.metadata.version.version,
                runtime_type=bundle.metadata.version.runtime_type,
                proxmox_template=bundle.metadata.version.proxmox_template,
                compose_bundle_path=bundle.metadata.version.compose_bundle_path,
                ansible_bundle_path=bundle.metadata.version.ansible_bundle_path,
                netbird_policy_template=bundle.metadata.version.netbird_policy_template,
                config_json=bundle.metadata.version.config_json,
            )
            session.add(version)
            await session.flush()
            
            # Add flags
            for flag in bundle.flags:
                f = Flag(
                    scenario_id=scenario.id,
                    key=flag.key,
                    value_hash=flag.value_hash,
                    points=flag.points,
                )
                session.add(f)
            
            # Add hints
            for i, (filename, content) in enumerate(sorted(bundle.hints.items())):
                hint = Hint(
                    scenario_id=scenario.id,
                    title=f"Hint {i+1}",
                    content=content,
                    sort_order=i + 1,
                )
                session.add(hint)
            
            await session.commit()
            print(f"Created scenario: {slug} with {len(bundle.flags)} flags and {len(bundle.hints)} hints")


async def seed_database():
    """Seed database with initial data."""
    print("Seeding database...")
    await create_default_roles()
    await create_sample_scenario()
    await load_scenarios_from_disk()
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
