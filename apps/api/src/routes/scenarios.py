"""Scenario routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.database import get_db_session
from src.models.database import Scenario
from src.schemas.schema import ScenarioDetailResponse, ScenarioResponse

router = APIRouter(prefix="/api/v1/scenarios", tags=["scenarios"])


@router.get("", response_model=list[ScenarioResponse])
async def list_scenarios(
    db: AsyncSession = Depends(get_db_session),
) -> list[ScenarioResponse]:
    """List all enabled scenarios."""
    stmt = select(Scenario).where(Scenario.enabled == True)
    result = await db.execute(stmt)
    scenarios = result.scalars().all()
    return [ScenarioResponse.from_orm(s) for s in scenarios]


@router.get("/{scenario_id}", response_model=ScenarioDetailResponse)
async def get_scenario(
    scenario_id: int,
    db: AsyncSession = Depends(get_db_session),
) -> ScenarioDetailResponse:
    """Get scenario details."""
    stmt = select(Scenario).where(Scenario.id == scenario_id)
    result = await db.execute(stmt)
    scenario = result.scalar_one_or_none()

    if not scenario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scenario not found",
        )

    return ScenarioDetailResponse.from_orm(scenario)
