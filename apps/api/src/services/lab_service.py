"""Service layer for lab management."""

import json
import logging
from datetime import datetime, timedelta
from typing import Optional
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.settings import settings
from src.models.database import (
    Lab,
    LabStatus,
    Scenario,
    ScenarioVersion,
    LabResource,
    AuditEvent,
    User,
)

logger = logging.getLogger(__name__)


class LabService:
    """Service for managing labs."""

    def __init__(self, session: AsyncSession, current_user: Optional[User] = None):
        """Initialize lab service."""
        self.session = session
        self.current_user = current_user

    async def get_lab(self, lab_id: int) -> Optional[Lab]:
        """Get lab by ID."""
        result = await self.session.execute(select(Lab).where(Lab.id == lab_id))
        return result.scalar_one_or_none()

    async def list_user_labs(self, user_id: int) -> list[Lab]:
        """List labs for a user."""
        result = await self.session.execute(
            select(Lab)
            .where(Lab.owner_user_id == user_id)
            .order_by(Lab.created_at.desc())
        )
        return result.scalars().all()

    async def list_active_labs(self) -> list[Lab]:
        """List all active labs (admin/instructor)."""
        result = await self.session.execute(
            select(Lab)
            .where(Lab.status.in_([LabStatus.PROVISIONING, LabStatus.ACTIVE]))
            .order_by(Lab.created_at.desc())
        )
        return result.scalars().all()

    async def launch_lab(
        self,
        scenario_id: int,
        user_id: int,
        team_id: Optional[int] = None,
        provisioner_type: str = "docker",
    ) -> Lab:
        """
        Launch a new lab.
        
        Steps:
        1. Validate scenario exists
        2. Get latest scenario version
        3. Create lab record
        4. Create NetBird group
        5. Enqueue provisioning job
        6. Log audit event
        """
        # Validate scenario
        scenario_result = await self.session.execute(
            select(Scenario).where(Scenario.id == scenario_id)
        )
        scenario = scenario_result.scalar_one_or_none()
        if not scenario:
            raise ValueError(f"Scenario {scenario_id} not found")

        # Get latest version
        version_result = await self.session.execute(
            select(ScenarioVersion)
            .where(ScenarioVersion.scenario_id == scenario_id)
            .order_by(ScenarioVersion.version.desc())
        )
        version = version_result.scalars().first()
        if not version:
            raise ValueError(f"No versions found for scenario {scenario_id}")

        # Generate unique identifiers
        lab_slug = f"{scenario.slug}-{uuid4().hex[:8]}"
        netbird_group_name = f"lab-{uuid4().hex[:12]}"
        range_network_cidr = "10.0.0.0/24"  # TODO: allocate from pool

        # Create lab record
        lab = Lab(
            scenario_id=scenario_id,
            scenario_version_id=version.id,
            owner_user_id=user_id,
            team_id=team_id,
            status=LabStatus.PROVISIONING,
            provisioner_type=provisioner_type,
            netbird_group_name=netbird_group_name,
            range_network_cidr=range_network_cidr,
            started_at=datetime.utcnow(),
            expires_at=datetime.utcnow() + timedelta(hours=4),  # 4 hour TTL
        )
        self.session.add(lab)
        await self.session.flush()

        # Log audit event
        audit = AuditEvent(
            actor_user_id=user_id,
            event_type="lab_launched",
            target_type="lab",
            target_id=lab.id,
            metadata_json={
                "scenario_id": scenario_id,
                "scenario_slug": scenario.slug,
                "team_id": team_id,
            },
        )
        self.session.add(audit)

        await self.session.commit()
        logger.info(f"Lab {lab.id} created for scenario {scenario_id} by user {user_id}")

        return lab

    async def reset_lab(self, lab_id: int, user_id: int) -> Lab:
        """
        Reset a lab to initial state.
        
        Steps:
        1. Get lab
        2. Verify ownership/permissions
        3. Stop and recreate resources
        4. Log audit event
        """
        lab = await self.get_lab(lab_id)
        if not lab:
            raise ValueError(f"Lab {lab_id} not found")

        # TODO: Implement reset logic (tear down and recreate)
        lab.status = LabStatus.RESETTING
        self.session.add(lab)

        # Log audit event
        audit = AuditEvent(
            actor_user_id=user_id,
            event_type="lab_reset",
            target_type="lab",
            target_id=lab_id,
        )
        self.session.add(audit)

        await self.session.commit()
        logger.info(f"Lab {lab_id} reset by user {user_id}")

        return lab

    async def destroy_lab(self, lab_id: int, user_id: int) -> Lab:
        """
        Destroy a lab and all resources.
        
        Steps:
        1. Get lab
        2. Verify ownership/permissions
        3. Delete all resources
        4. Remove NetBird group
        5. Update lab status
        6. Log audit event
        """
        lab = await self.get_lab(lab_id)
        if not lab:
            raise ValueError(f"Lab {lab_id} not found")

        # Update status
        lab.status = LabStatus.DESTROYED
        lab.stopped_at = datetime.utcnow()
        self.session.add(lab)

        # Log audit event
        audit = AuditEvent(
            actor_user_id=user_id,
            event_type="lab_destroyed",
            target_type="lab",
            target_id=lab_id,
        )
        self.session.add(audit)

        await self.session.commit()
        logger.info(f"Lab {lab_id} destroyed by user {user_id}")

        return lab

    async def get_lab_status(self, lab_id: int) -> dict:
        """Get comprehensive lab status."""
        lab = await self.get_lab(lab_id)
        if not lab:
            raise ValueError(f"Lab {lab_id} not found")

        # Get resources
        resources_result = await self.session.execute(
            select(LabResource).where(LabResource.lab_id == lab_id)
        )
        resources = resources_result.scalars().all()

        return {
            "lab_id": lab.id,
            "status": lab.status.value,
            "scenario_id": lab.scenario_id,
            "owner_user_id": lab.owner_user_id,
            "netbird_group_name": lab.netbird_group_name,
            "range_network_cidr": lab.range_network_cidr,
            "started_at": lab.started_at,
            "expires_at": lab.expires_at,
            "resources_count": len(resources),
            "resources": [
                {
                    "id": r.id,
                    "type": r.resource_type,
                    "ref": r.resource_ref,
                    "hostname": r.hostname,
                    "ip_address": r.ip_address,
                }
                for r in resources
            ],
        }
