"""Hints and flags routes."""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime
import hashlib
import hmac

from src.db.database import get_db_session
from src.models.database import (
    Lab, Hint, Flag, FlagSubmission, Scenario
)
from src.schemas.schema import HintResponse, FlagResponse
from src.services.audit_service import AuditService
from src.middleware.dependencies import get_current_user

router = APIRouter(prefix="/api/v1/labs", tags=["hints-flags"])


@router.get("/{lab_id}/hints", response_model=list[HintResponse])
async def get_lab_hints(
    lab_id: int,
    db: AsyncSession = Depends(get_db_session),
    current_user = Depends(get_current_user),
) -> list[HintResponse]:
    """Get hints for a lab's scenario."""
    try:
        # Get lab and verify access
        lab_result = await db.execute(select(Lab).where(Lab.id == lab_id))
        lab = lab_result.scalar_one_or_none()
        
        if not lab:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Lab not found",
            )
        
        # Verify user has access to this lab
        if lab.owner_user_id != current_user.id and "admin" not in [r.name for r in current_user.roles]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied",
            )
        
        # Get hints for the scenario
        hints_result = await db.execute(
            select(Hint)
            .where(Hint.scenario_id == lab.scenario_id)
            .order_by(Hint.sort_order)
        )
        hints = hints_result.scalars().all()
        
        return [HintResponse.from_orm(h) for h in hints]
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get hints: {str(e)}",
        )


@router.get("/{lab_id}/flags", response_model=list[FlagResponse])
async def get_lab_flags(
    lab_id: int,
    db: AsyncSession = Depends(get_db_session),
    current_user = Depends(get_current_user),
) -> list[FlagResponse]:
    """Get flags for a lab's scenario."""
    try:
        # Get lab and verify access
        lab_result = await db.execute(select(Lab).where(Lab.id == lab_id))
        lab = lab_result.scalar_one_or_none()
        
        if not lab:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Lab not found",
            )
        
        # Verify user has access to this lab
        if lab.owner_user_id != current_user.id and "admin" not in [r.name for r in current_user.roles]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied",
            )
        
        # Get flags for the scenario (don't include values)
        flags_result = await db.execute(
            select(Flag)
            .where(Flag.scenario_id == lab.scenario_id)
            .order_by(Flag.id)
        )
        flags = flags_result.scalars().all()
        
        return [
            FlagResponse(
                id=f.id,
                key=f.key,
                points=f.points,
            )
            for f in flags
        ]
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get flags: {str(e)}",
        )


@router.post("/{lab_id}/flags/submit", response_model=dict)
async def submit_flag(
    lab_id: int,
    flag_key: str = Query(..., description="Flag key"),
    flag_value: str = Query(..., description="Flag value to submit"),
    db: AsyncSession = Depends(get_db_session),
    current_user = Depends(get_current_user),
) -> dict:
    """Submit a flag for validation."""
    try:
        # Get lab and verify access
        lab_result = await db.execute(select(Lab).where(Lab.id == lab_id))
        lab = lab_result.scalar_one_or_none()
        
        if not lab:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Lab not found",
            )
        
        # Verify user has access
        if lab.owner_user_id != current_user.id and "admin" not in [r.name for r in current_user.roles]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied",
            )
        
        # Get the flag
        flag_result = await db.execute(
            select(Flag).where(
                Flag.scenario_id == lab.scenario_id,
                Flag.key == flag_key,
            )
        )
        flag = flag_result.scalar_one_or_none()
        
        if not flag:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Flag not found",
            )
        
        # Validate flag value
        # Simple hash-based validation: hash the submitted value and compare
        submitted_hash = hashlib.sha256(flag_value.encode()).hexdigest()
        is_correct = hmac.compare_digest(submitted_hash, flag.value_hash)
        
        # Create submission record
        submission = FlagSubmission(
            flag_id=flag.id,
            lab_id=lab_id,
            user_id=current_user.id,
            submitted_at=datetime.utcnow(),
            is_correct=is_correct,
        )
        db.add(submission)
        await db.commit()
        
        # Log audit event
        audit_service = AuditService(db)
        await audit_service.log_event(
            actor_user_id=current_user.id,
            event_type="flag_submitted",
            target_type="lab",
            target_id=lab_id,
            metadata={
                "flag_key": flag_key,
                "is_correct": is_correct,
                "points": flag.points if is_correct else 0,
            },
        )
        
        return {
            "success": True,
            "is_correct": is_correct,
            "flag_key": flag_key,
            "points": flag.points if is_correct else 0,
            "message": (
                "Flag is correct!" if is_correct
                else "Flag is incorrect. Try again."
            ),
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to submit flag: {str(e)}",
        )


@router.get("/{lab_id}/submissions", response_model=dict)
async def get_my_submissions(
    lab_id: int,
    db: AsyncSession = Depends(get_db_session),
    current_user = Depends(get_current_user),
) -> dict:
    """Get current user's flag submissions for a lab."""
    try:
        # Get lab and verify access
        lab_result = await db.execute(select(Lab).where(Lab.id == lab_id))
        lab = lab_result.scalar_one_or_none()
        
        if not lab:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Lab not found",
            )
        
        # Verify user has access
        if lab.owner_user_id != current_user.id and "admin" not in [r.name for r in current_user.roles]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied",
            )
        
        # Get submissions
        submissions_result = await db.execute(
            select(FlagSubmission)
            .where(
                FlagSubmission.lab_id == lab_id,
                FlagSubmission.user_id == current_user.id,
            )
            .order_by(FlagSubmission.submitted_at.desc())
        )
        submissions = submissions_result.scalars().all()
        
        # Calculate total points earned
        correct_submissions = [s for s in submissions if s.is_correct]
        total_points = 0
        for submission in correct_submissions:
            flag_result = await db.execute(select(Flag).where(Flag.id == submission.flag_id))
            flag = flag_result.scalar_one_or_none()
            if flag:
                total_points += flag.points
        
        return {
            "lab_id": lab_id,
            "total_submissions": len(submissions),
            "correct_submissions": len(correct_submissions),
            "total_points_earned": total_points,
            "submissions": [
                {
                    "id": s.id,
                    "flag_id": s.flag_id,
                    "submitted_at": s.submitted_at.isoformat(),
                    "is_correct": s.is_correct,
                }
                for s in submissions
            ],
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get submissions: {str(e)}",
        )
