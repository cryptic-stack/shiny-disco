"""Service layer for scenario management and ingestion."""

import json
import logging
import sys
from pathlib import Path
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.settings import settings
from src.models.database import (
    Scenario,
    ScenarioVersion,
    Flag,
    Hint,
    LaunchType,
    ProvisionerType,
)

# Add packages to path for scenario loader
packages_path = Path(__file__).parent.parent.parent / "packages"  # up 3 from services
if str(packages_path) not in sys.path:
    sys.path.insert(0, str(packages_path))

from common.scenario_loader import ScenarioLoader

logger = logging.getLogger(__name__)


class ScenarioService:
    """Service for managing scenarios."""

    def __init__(self, session: AsyncSession):
        """Initialize scenario service."""
        self.session = session
        self.scenarios_dir = Path(settings.SCENARIOS_DIR)

    async def get_scenario(self, scenario_id: int) -> Optional[Scenario]:
        """Get scenario by ID."""
        result = await self.session.execute(
            select(Scenario).where(Scenario.id == scenario_id)
        )
        return result.scalar_one_or_none()

    async def get_scenario_by_slug(self, slug: str) -> Optional[Scenario]:
        """Get scenario by slug."""
        result = await self.session.execute(
            select(Scenario).where(Scenario.slug == slug)
        )
        return result.scalar_one_or_none()

    async def list_scenarios(self, enabled_only: bool = True) -> list[Scenario]:
        """List all scenarios."""
        query = select(Scenario)
        if enabled_only:
            query = query.where(Scenario.enabled == True)
        query = query.order_by(Scenario.title)

        result = await self.session.execute(query)
        return result.scalars().all()

    async def ingest_scenarios_from_disk(self) -> dict[str, bool]:
        """
        Load all scenarios from disk and ingest into database.
        Returns dict of scenario_slug -> success.
        """
        if not self.scenarios_dir.exists():
            logger.warning(f"Scenarios directory not found: {self.scenarios_dir}")
            return {}

        logger.info(f"Loading scenarios from: {self.scenarios_dir}")

        try:
            loader = ScenarioLoader(self.scenarios_dir)
            bundles = loader.load_all()
        except Exception as e:
            logger.error(f"Failed to load scenarios: {e}")
            return {}

        results = {}

        for slug, bundle in bundles.items():
            try:
                # Check if scenario exists
                existing = await self.get_scenario_by_slug(slug)

                if existing:
                    logger.info(f"Scenario already exists: {slug}")
                    results[slug] = False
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
                    tags=",".join(bundle.metadata.tags) if bundle.metadata.tags else None,
                )
                self.session.add(scenario)
                await self.session.flush()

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
                self.session.add(version)
                await self.session.flush()

                # Add flags
                for flag in bundle.flags:
                    f = Flag(
                        scenario_id=scenario.id,
                        key=flag.key,
                        value_hash=flag.value_hash,
                        points=flag.points,
                    )
                    self.session.add(f)

                # Add hints
                for i, (filename, content) in enumerate(sorted(bundle.hints.items())):
                    hint = Hint(
                        scenario_id=scenario.id,
                        title=f"Hint {i + 1}",
                        content=content,
                        sort_order=i + 1,
                    )
                    self.session.add(hint)

                await self.session.commit()
                logger.info(
                    f"✅ Created scenario: {slug} with {len(bundle.flags)} flags and {len(bundle.hints)} hints"
                )
                results[slug] = True

            except Exception as e:
                logger.error(f"Failed to ingest scenario {slug}: {e}")
                await self.session.rollback()
                results[slug] = False

        return results

    async def get_scenario_details(self, scenario_id: int) -> Optional[dict]:
        """Get detailed scenario information including flags and hints."""
        scenario = await self.get_scenario(scenario_id)
        if not scenario:
            return None

        # Get latest version
        result = await self.session.execute(
            select(ScenarioVersion)
            .where(ScenarioVersion.scenario_id == scenario_id)
            .order_by(ScenarioVersion.version.desc())
        )
        version = result.scalars().first()

        # Get flags
        result = await self.session.execute(
            select(Flag).where(Flag.scenario_id == scenario_id)
        )
        flags = result.scalars().all()

        # Get hints
        result = await self.session.execute(
            select(Hint)
            .where(Hint.scenario_id == scenario_id)
            .order_by(Hint.sort_order)
        )
        hints = result.scalars().all()

        return {
            "scenario": scenario,
            "version": version,
            "flags": flags,
            "hints": hints,
        }
