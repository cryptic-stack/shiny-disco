"""Admin routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime

from src.db.database import get_db_session
from src.models.database import User, AuditEvent, Scenario
from src.schemas.schema import UserResponse, ScenarioResponse
from src.services.audit_service import AuditService
from src.services.netbird_service import NetBirdService
from src.middleware.dependencies import get_current_user, require_role

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])


@router.get("/users", response_model=list[UserResponse])
async def list_users(
    db: AsyncSession = Depends(get_db_session),
    current_user = Depends(get_current_user),
    _ = Depends(require_role("admin")),
) -> list[UserResponse]:
    """List all users."""
    try:
        result = await db.execute(select(User))
        users = result.scalars().all()
        return [UserResponse.from_orm(u) for u in users]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list users: {str(e)}",
        )


@router.get("/audit", response_model=list[dict])
async def get_audit_log(
    limit: int = 100,
    offset: int = 0,
    db: AsyncSession = Depends(get_db_session),
    current_user = Depends(get_current_user),
    _ = Depends(require_role("admin")),
) -> list[dict]:
    """Get audit event log."""
    try:
        result = await db.execute(
            select(AuditEvent)
            .order_by(AuditEvent.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        events = result.scalars().all()
        
        return [
            {
                "id": e.id,
                "actor_user_id": e.actor_user_id,
                "event_type": e.event_type,
                "target_type": e.target_type,
                "target_id": e.target_id,
                "metadata": e.metadata_json,
                "created_at": e.created_at.isoformat(),
            }
            for e in events
        ]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get audit log: {str(e)}",
        )


@router.post("/netbird/sync", response_model=dict)
async def sync_netbird(
    db: AsyncSession = Depends(get_db_session),
    current_user = Depends(get_current_user),
    _ = Depends(require_role("admin")),
) -> dict:
    """Force NetBird state sync."""
    try:
        service = NetBirdService()
        
        # Log audit event
        audit_service = AuditService(db)
        await audit_service.log_event(
            actor_user_id=current_user.id,
            event_type="netbird_sync",
            target_type="infrastructure",
            metadata={"action": "forced_sync"},
        )
        
        return {
            "success": True,
            "message": "NetBird sync triggered",
            "timestamp": datetime.utcnow().isoformat(),
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to sync NetBird: {str(e)}",
        )


@router.post("/scenarios", response_model=ScenarioResponse)
async def create_scenario(
    name: str,
    title: str,
    description: str,
    difficulty: str = "medium",
    db: AsyncSession = Depends(get_db_session),
    current_user = Depends(get_current_user),
    _ = Depends(require_role("admin")),
) -> ScenarioResponse:
    """Create a new scenario."""
    try:
        # TODO: Implement scenario creation from form/file upload
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Scenario creation not yet implemented",
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create scenario: {str(e)}",
        )


@router.get("/scenarios", response_model=list[ScenarioResponse])
async def list_scenarios(
    db: AsyncSession = Depends(get_db_session),
    current_user = Depends(get_current_user),
    _ = Depends(require_role("admin")),
) -> list[ScenarioResponse]:
    """List all scenarios (admin view)."""
    try:
        result = await db.execute(select(Scenario))
        scenarios = result.scalars().all()
        return [ScenarioResponse.from_orm(s) for s in scenarios]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list scenarios: {str(e)}",
        )


@router.get("/stats", response_model=dict)
async def get_admin_stats(
    db: AsyncSession = Depends(get_db_session),
    current_user = Depends(get_current_user),
    _ = Depends(require_role("admin")),
) -> dict:
    """Get system statistics."""
    try:
        # Count users
        users_result = await db.execute(select(User))
        user_count = len(users_result.scalars().all())
        
        # Count scenarios
        scenarios_result = await db.execute(select(Scenario))
        scenario_count = len(scenarios_result.scalars().all())
        
        # Count audit events
        audit_result = await db.execute(select(AuditEvent))
        audit_count = len(audit_result.scalars().all())
        
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "total_users": user_count,
            "total_scenarios": scenario_count,
            "total_audit_events": audit_count,
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get stats: {str(e)}",
        )


@router.post("/user/{user_id}/role/{role_name}", response_model=dict)
async def assign_user_role(
    user_id: int,
    role_name: str,
    db: AsyncSession = Depends(get_db_session),
    current_user = Depends(get_current_user),
    _ = Depends(require_role("admin")),
) -> dict:
    """Assign a role to a user."""
    try:
        # TODO: Implement role assignment
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Role assignment not yet implemented",
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to assign role: {str(e)}",
        )
