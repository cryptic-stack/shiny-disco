"""Scenario routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, count
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.database import get_db_session
from src.models.database import Scenario, Flag, Hint, ScenarioVersion
from src.schemas.schema import ScenarioDetailResponse, ScenarioResponse, HintResponse
from src.services.scenario_service import ScenarioService

router = APIRouter(prefix="/api/v1/scenarios", tags=["scenarios"])


@router.get("", response_model=list[ScenarioResponse])
async def list_scenarios(
    db: AsyncSession = Depends(get_db_session),
) -> list[ScenarioResponse]:
    """List all enabled scenarios."""
    stmt = select(Scenario).where(Scenario.enabled == True).order_by(Scenario.title)
    result = await db.execute(stmt)
    scenarios = result.scalars().all()
    return [ScenarioResponse.from_orm(s) for s in scenarios]


@router.get("/{scenario_id}", response_model=ScenarioDetailResponse)
async def get_scenario(
    scenario_id: int,
    db: AsyncSession = Depends(get_db_session),
) -> ScenarioDetailResponse:
    """Get scenario details with hints and flags count."""
    stmt = select(Scenario).where(Scenario.id == scenario_id)
    result = await db.execute(stmt)
    scenario = result.scalar_one_or_none()

    if not scenario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scenario not found",
        )

    # Get counts
    flags_result = await db.execute(
        select(count(Flag.id)).where(Flag.scenario_id == scenario_id)
    )
    flags_count = flags_result.scalar() or 0

    hints_result = await db.execute(
        select(count(Hint.id)).where(Hint.scenario_id == scenario_id)
    )
    hints_count = hints_result.scalar() or 0

    response = ScenarioDetailResponse.from_orm(scenario)
    response.flags_count = flags_count
    response.hints_count = hints_count
    return response


@router.get("/{scenario_id}/hints", response_model=list[HintResponse])
async def get_scenario_hints(
    scenario_id: int,
    db: AsyncSession = Depends(get_db_session),
) -> list[HintResponse]:
    """Get hints for a scenario."""
    # Verify scenario exists
    stmt = select(Scenario).where(Scenario.id == scenario_id)
    result = await db.execute(stmt)
    if not result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scenario not found",
        )

    # Get hints
    stmt = (
        select(Hint)
        .where(Hint.scenario_id == scenario_id)
        .order_by(Hint.sort_order)
    )
    result = await db.execute(stmt)
    hints = result.scalars().all()
    return [HintResponse.from_orm(h) for h in hints]


@router.post("/ingest-from-disk")
async def ingest_scenarios(
    db: AsyncSession = Depends(get_db_session),
) -> dict[str, bool]:
    """Ingest scenarios from disk (admin only - implement role check)."""
    service = ScenarioService(db)
    results = await service.ingest_scenarios_from_disk()
    return results

