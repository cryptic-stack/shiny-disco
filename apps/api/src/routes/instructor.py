"""Instructor routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime

from src.db.database import get_db_session
from src.models.database import Lab, Hint, FlagSubmission
from src.schemas.schema import LabResponse
from src.services.lab_service import LabService
from src.services.audit_service import AuditService
from src.middleware.dependencies import get_current_user, require_role

router = APIRouter(prefix="/api/v1/instructor", tags=["instructor"])


@router.get("/labs", response_model=list[LabResponse])
async def get_all_labs(
    db: AsyncSession = Depends(get_db_session),
    current_user = Depends(get_current_user),
    _ = Depends(require_role("instructor")),
) -> list[LabResponse]:
    """Get all active labs (instructor view)."""
    try:
        # Fetch all active labs
        result = await db.execute(select(Lab).where(Lab.status == "active"))
        labs = result.scalars().all()
        return [LabResponse.from_orm(l) for l in labs]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch labs: {str(e)}",
        )


@router.post("/{lab_id}/hint", response_model=dict)
async def inject_hint(
    lab_id: int,
    hint_number: int,
    db: AsyncSession = Depends(get_db_session),
    current_user = Depends(get_current_user),
    _ = Depends(require_role("instructor")),
) -> dict:
    """Inject a hint into a lab (notify students)."""
    try:
        # Get lab
        lab_result = await db.execute(select(Lab).where(Lab.id == lab_id))
        lab = lab_result.scalar_one_or_none()
        
        if not lab:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Lab not found",
            )
        
        # Get hint
        hint_result = await db.execute(
            select(Hint).where(
                Hint.scenario_id == lab.scenario_id,
                Hint.sort_order == hint_number,
            )
        )
        hint = hint_result.scalar_one_or_none()
        
        if not hint:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Hint not found",
            )
        
        # Log audit event
        audit_service = AuditService(db)
        await audit_service.log_event(
            actor_user_id=current_user.id,
            event_type="hint_injected",
            target_type="lab",
            target_id=lab_id,
            metadata={
                "hint_number": hint_number,
                "hint_content": hint.content,
            },
        )
        
        return {
            "success": True,
            "hint_number": hint_number,
            "content": hint.content,
            "message": f"Hint {hint_number} injected for lab {lab_id}",
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to inject hint: {str(e)}",
        )


@router.post("/{lab_id}/reset", response_model=dict)
async def instructor_reset_lab(
    lab_id: int,
    db: AsyncSession = Depends(get_db_session),
    current_user = Depends(get_current_user),
    _ = Depends(require_role("instructor")),
) -> dict:
    """Reset a lab (instructor override)."""
    try:
        service = LabService(db, current_user)
        lab = await service.reset_lab(lab_id, current_user.id)
        
        # Log audit
        audit_service = AuditService(db)
        await audit_service.log_event(
            actor_user_id=current_user.id,
            event_type="lab_reset",
            target_type="lab",
            target_id=lab_id,
            metadata={"reset_by": "instructor"},
        )
        
        return {
            "success": True,
            "lab_id": lab.id,
            "status": lab.status,
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to reset lab: {str(e)}",
        )


@router.get("/{lab_id}/submissions", response_model=list[dict])
async def get_lab_submissions(
    lab_id: int,
    db: AsyncSession = Depends(get_db_session),
    current_user = Depends(get_current_user),
    _ = Depends(require_role("instructor")),
) -> list[dict]:
    """Get all flag submissions for a lab."""
    try:
        # Get lab to verify it exists
        lab_result = await db.execute(select(Lab).where(Lab.id == lab_id))
        lab = lab_result.scalar_one_or_none()
        
        if not lab:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Lab not found",
            )
        
        # Get submissions
        submission_result = await db.execute(
            select(FlagSubmission).where(FlagSubmission.lab_id == lab_id)
        )
        submissions = submission_result.scalars().all()
        
        return [
            {
                "id": s.id,
                "flag_id": s.flag_id,
                "user_id": s.user_id,
                "submitted_at": s.submitted_at.isoformat(),
                "is_correct": s.is_correct,
            }
            for s in submissions
        ]
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get submissions: {str(e)}",
        )


@router.get("/teams/summary", response_model=dict)
async def get_team_summary(
    db: AsyncSession = Depends(get_db_session),
    current_user = Depends(get_current_user),
    _ = Depends(require_role("instructor")),
) -> dict:
    """Get summary of all team labs and progress."""
    try:
        # Get all active labs
        labs_result = await db.execute(select(Lab))
        labs = labs_result.scalars().all()
        
        # Group by team
        teams = {}
        for lab in labs:
            team_id = lab.team_id or f"user_{lab.owner_user_id}"
            if team_id not in teams:
                teams[team_id] = {
                    "team_id": team_id,
                    "total_labs": 0,
                    "active_labs": 0,
                    "destroyed_labs": 0,
                }
            
            teams[team_id]["total_labs"] += 1
            if lab.status == "active":
                teams[team_id]["active_labs"] += 1
            elif lab.status == "destroyed":
                teams[team_id]["destroyed_labs"] += 1
        
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "teams": list(teams.values()),
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get team summary: {str(e)}",
        )
