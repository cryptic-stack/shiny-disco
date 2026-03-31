"""Cleanup service for expired labs and resources."""

import logging
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.database import Lab, LabStatus
from src.services.docker_provisioner import DockerProvisioner
from src.services.audit_service import AuditService
from src.config.settings import settings

logger = logging.getLogger(__name__)


class CleanupService:
    """Service for cleaning up expired resources."""

    def __init__(self, db: AsyncSession):
        """Initialize cleanup service."""
        self.db = db
        self.provisioner = DockerProvisioner()
        self.audit_service = AuditService(db)

    async def cleanup_expired_labs(self) -> dict:
        """
        Clean up labs that have expired.
        
        A lab is considered expired if it exceeds its TTL or is in a terminal state
        for a long time.
        
        Returns:
            Summary dict with counts
        """
        try:
            now = datetime.utcnow()
            ttl_threshold = now - timedelta(minutes=settings.labs_ttl_minutes)
            
            # Find expired active labs
            result = await self.db.execute(
                select(Lab).where(
                    (Lab.status == LabStatus.ACTIVE) &
                    (Lab.started_at < ttl_threshold)
                )
            )
            expired_labs = result.scalars().all()
            
            destroyed_count = 0
            failed_count = 0
            
            for lab in expired_labs:
                try:
                    logger.info(f"Auto-destroying expired lab {lab.id}")
                    
                    # Destroy the lab
                    success = await self.provisioner.destroy_lab(lab)
                    
                    if success:
                        lab.status = LabStatus.DESTROYED
                        lab.stopped_at = now
                        self.db.add(lab)
                        destroyed_count += 1
                        
                        # Log audit event
                        await self.audit_service.log_event(
                            event_type="lab_auto_destroyed",
                            target_type="lab",
                            target_id=lab.id,
                            metadata={
                                "reason": "ttl_expired",
                                "ttl_minutes": settings.labs_ttl_minutes,
                            },
                        )
                    else:
                        failed_count += 1
                        logger.error(f"Failed to destroy expired lab {lab.id}")
                        
                except Exception as e:
                    logger.error(f"Error destroying lab {lab.id}: {e}")
                    failed_count += 1
            
            await self.db.commit()
            
            return {
                "destroyed_labs": destroyed_count,
                "failed_cleanups": failed_count,
                "timestamp": now.isoformat(),
            }
            
        except Exception as e:
            logger.error(f"Cleanup job failed: {e}")
            return {
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat(),
            }

    async def cleanup_orphaned_resources(self) -> dict:
        """
        Clean up resources left behind from labs.
        
        This includes Docker containers and volumes without corresponding lab records.
        """
        try:
            # TODO: Implement orphaned resource detection and cleanup
            # This would require:
            # 1. List all lab-* containers/projects
            # 2. Cross-reference with database labs
            # 3. Remove ones not in database
            
            logger.info("Orphaned resource cleanup not yet implemented")
            return {
                "status": "not_implemented",
                "timestamp": datetime.utcnow().isoformat(),
            }
            
        except Exception as e:
            logger.error(f"Orphaned resource cleanup failed: {e}")
            return {
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat(),
            }

    async def cleanup_database_records(self) -> dict:
        """
        Clean up old audit logs and other non-critical database records.
        
        Keeps audit logs for configurable retention period (default: 90 days).
        """
        try:
            from src.models.database import AuditEvent
            
            now = datetime.utcnow()
            retention_days = 90
            cutoff_date = now - timedelta(days=retention_days)
            
            # Delete old audit events
            result = await self.db.execute(
                select(AuditEvent).where(AuditEvent.created_at < cutoff_date)
            )
            old_events = result.scalars().all()
            
            deleted_count = len(old_events)
            for event in old_events:
                await self.db.delete(event)
            
            await self.db.commit()
            
            logger.info(f"Cleaned up {deleted_count} old audit events")
            
            return {
                "deleted_audit_events": deleted_count,
                "retention_days": retention_days,
                "timestamp": now.isoformat(),
            }
            
        except Exception as e:
            logger.error(f"Database cleanup failed: {e}")
            return {
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat(),
            }
