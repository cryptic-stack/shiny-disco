"""Lab routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.database import get_db_session
from src.models.database import Lab, LabStatus, ProvisionerType, Scenario
from src.schemas.schema import LabDetailResponse, LabLaunchRequest, LabResponse
from src.services.lab_service import LabService
from src.middleware.dependencies import get_current_user

router = APIRouter(prefix="/api/v1/labs", tags=["labs"])


@router.get("", response_model=list[LabResponse])
async def list_labs(
    db: AsyncSession = Depends(get_db_session),
    current_user = Depends(get_current_user),
) -> list[LabResponse]:
    """List current user's labs."""
    service = LabService(db, current_user)
    labs = await service.list_user_labs(current_user.id)
    return [LabResponse.from_orm(l) for l in labs]


@router.get("/{lab_id}", response_model=LabDetailResponse)
async def get_lab(
    lab_id: int,
    db: AsyncSession = Depends(get_db_session),
    current_user = Depends(get_current_user),
) -> LabDetailResponse:
    """Get lab details."""
    service = LabService(db, current_user)
    lab = await service.get_lab(lab_id)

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

    response = LabDetailResponse.from_orm(lab)
    
    # Get scenario title
    scenario_result = await db.execute(select(Scenario).where(Scenario.id == lab.scenario_id))
    scenario = scenario_result.scalar_one_or_none()
    if scenario:
        response.scenario_title = scenario.title

    return response


@router.post("/scenarios/{scenario_id}/launch", response_model=LabResponse)
async def launch_lab(
    scenario_id: int,
    request: LabLaunchRequest,
    db: AsyncSession = Depends(get_db_session),
    current_user = Depends(get_current_user),
) -> LabResponse:
    """Launch a new lab for a scenario."""
    try:
        service = LabService(db, current_user)
        lab = await service.launch_lab(
            scenario_id=scenario_id,
            user_id=current_user.id,
            team_id=request.team_id,
            provisioner_type="docker",  # Default to docker for MVP
        )
        return LabResponse.from_orm(lab)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to launch lab",
        )


@router.post("/{lab_id}/reset", response_model=LabResponse)
async def reset_lab(
    lab_id: int,
    db: AsyncSession = Depends(get_db_session),
    current_user = Depends(get_current_user),
) -> LabResponse:
    """Reset an active lab to initial state."""
    try:
        service = LabService(db, current_user)
        lab = await service.reset_lab(lab_id, current_user.id)
        return LabResponse.from_orm(lab)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to reset lab",
        )


@router.post("/{lab_id}/destroy", response_model=LabResponse)
async def destroy_lab(
    lab_id: int,
    db: AsyncSession = Depends(get_db_session),
    current_user = Depends(get_current_user),
) -> LabResponse:
    """Destroy a lab and all resources."""
    try:
        service = LabService(db, current_user)
        lab = await service.destroy_lab(lab_id, current_user.id)
        return LabResponse.from_orm(lab)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to destroy lab",
        )


@router.get("/{lab_id}/status", response_model=dict)
async def get_lab_status(
    lab_id: int,
    db: AsyncSession = Depends(get_db_session),
    current_user = Depends(get_current_user),
) -> dict:
    """Get comprehensive lab status including resources."""
    try:
        service = LabService(db, current_user)
        return await service.get_lab_status(lab_id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )

) -> LabResponse:
    """Destroy a lab and clean up resources."""
    # TODO: Implement lab destroy logic
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Lab destroy not yet implemented",
    )
