"""Lab routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.database import get_db_session
from src.models.database import Lab, LabStatus, ProvisionerType
from src.schemas.schema import LabDetailResponse, LabLaunchRequest, LabResponse

router = APIRouter(prefix="/api/v1/labs", tags=["labs"])


@router.get("", response_model=list[LabResponse])
async def list_labs(
    db: AsyncSession = Depends(get_db_session),
) -> list[LabResponse]:
    """List user's labs."""
    # TODO: Filter by current user when auth is implemented
    stmt = select(Lab).order_by(Lab.created_at.desc())
    result = await db.execute(stmt)
    labs = result.scalars().all()
    return [LabResponse.from_orm(l) for l in labs]


@router.get("/{lab_id}", response_model=LabDetailResponse)
async def get_lab(
    lab_id: int,
    db: AsyncSession = Depends(get_db_session),
) -> LabDetailResponse:
    """Get lab details."""
    stmt = select(Lab).where(Lab.id == lab_id)
    result = await db.execute(stmt)
    lab = result.scalar_one_or_none()

    if not lab:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lab not found",
        )

    return LabDetailResponse.from_orm(lab)


@router.post("/scenarios/{scenario_id}/launch", response_model=LabResponse)
async def launch_lab(
    scenario_id: int,
    request: LabLaunchRequest,
    db: AsyncSession = Depends(get_db_session),
) -> LabResponse:
    """Launch a new lab."""
    # TODO: Implement lab launch logic
    # 1. Validate scenario exists
    # 2. Create lab record
    # 3. Enqueue provisioning job
    # 4. Add NetBird group
    # 5. Return lab details
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Lab launch not yet implemented",
    )


@router.post("/{lab_id}/reset", response_model=LabResponse)
async def reset_lab(
    lab_id: int,
    db: AsyncSession = Depends(get_db_session),
) -> LabResponse:
    """Reset an active lab to initial state."""
    # TODO: Implement lab reset logic
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Lab reset not yet implemented",
    )


@router.post("/{lab_id}/destroy", response_model=LabResponse)
async def destroy_lab(
    lab_id: int,
    db: AsyncSession = Depends(get_db_session),
) -> LabResponse:
    """Destroy a lab and clean up resources."""
    # TODO: Implement lab destroy logic
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Lab destroy not yet implemented",
    )
