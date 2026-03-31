"""Audit logging service."""

from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from src.models.database import AuditEvent, AuditEventType


class AuditService:
    """Service for creating and querying audit events."""

    def __init__(self, db: AsyncSession):
        """Initialize audit service."""
        self.db = db

    async def log_event(
        self,
        event_type: AuditEventType,
        actor_user_id: Optional[int] = None,
        target_type: Optional[str] = None,
        target_id: Optional[int] = None,
        metadata: Optional[dict] = None,
    ) -> AuditEvent:
        """Create an audit event."""
        event = AuditEvent(
            actor_user_id=actor_user_id,
            event_type=event_type,
            target_type=target_type,
            target_id=target_id,
            metadata_json=metadata or {},
        )
        self.db.add(event)
        await self.db.commit()
        return event

    async def log_user_login(self, user_id: int) -> AuditEvent:
        """Log user login event."""
        return await self.log_event(
            event_type=AuditEventType.USER_LOGIN,
            actor_user_id=user_id,
        )

    async def log_user_logout(self, user_id: int) -> AuditEvent:
        """Log user logout event."""
        return await self.log_event(
            event_type=AuditEventType.USER_LOGOUT,
            actor_user_id=user_id,
        )

    async def log_lab_launched(
        self, user_id: int, lab_id: int, scenario_id: int
    ) -> AuditEvent:
        """Log lab launch event."""
        return await self.log_event(
            event_type=AuditEventType.SCENARIO_LAUNCHED,
            actor_user_id=user_id,
            target_type="lab",
            target_id=lab_id,
            metadata={"scenario_id": scenario_id},
        )

    async def log_lab_reset(self, user_id: int, lab_id: int) -> AuditEvent:
        """Log lab reset event."""
        return await self.log_event(
            event_type=AuditEventType.LAB_RESET,
            actor_user_id=user_id,
            target_type="lab",
            target_id=lab_id,
        )

    async def log_lab_destroyed(self, user_id: int, lab_id: int) -> AuditEvent:
        """Log lab destroy event."""
        return await self.log_event(
            event_type=AuditEventType.LAB_DESTROYED,
            actor_user_id=user_id,
            target_type="lab",
            target_id=lab_id,
        )

    async def log_flag_submitted(
        self, user_id: int, lab_id: int, flag_id: int, is_correct: bool
    ) -> AuditEvent:
        """Log flag submission event."""
        return await self.log_event(
            event_type=AuditEventType.FLAG_SUBMITTED,
            actor_user_id=user_id,
            target_type="flag",
            target_id=flag_id,
            metadata={"lab_id": lab_id, "is_correct": is_correct},
        )

    async def log_hint_injected(
        self, user_id: int, lab_id: int, hint_id: int
    ) -> AuditEvent:
        """Log hint injection event."""
        return await self.log_event(
            event_type=AuditEventType.HINT_INJECTED,
            actor_user_id=user_id,
            target_type="hint",
            target_id=hint_id,
            metadata={"lab_id": lab_id},
        )
