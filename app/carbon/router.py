from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.carbon.schemas import (
    EmissionFactorCreate,
    EmissionFactorUpdate,
    EmissionFactorOut,
    CarbonCalculationRequest,
    CarbonEmissionOut,
    CarbonAggregateOut,
    CarbonIntensityOut,
    FactorVersionInfo,
)
from app.carbon.service import EmissionFactorService, CarbonCalculationService
from app.common.response import ok, paged
from app.database import get_db

router = APIRouter()


@router.post("/factor")
async def create_factor(data: EmissionFactorCreate, session: AsyncSession = Depends(get_db)):
    factor = await EmissionFactorService.create_factor(session, data)
    return ok(EmissionFactorOut.model_validate(factor).model_dump())


@router.put("/factor/{factor_id}")
async def update_factor(factor_id: int, data: EmissionFactorUpdate, session: AsyncSession = Depends(get_db)):
    factor = await EmissionFactorService.update_factor(session, factor_id, data)
    return ok(EmissionFactorOut.model_validate(factor).model_dump())


@router.get("/factor")
async def list_factors(
    scope: Optional[int] = Query(None),
    fuel_type: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    session: AsyncSession = Depends(get_db),
):
    factors = await EmissionFactorService.list_factors(session, scope, fuel_type, is_active)
    items = [EmissionFactorOut.model_validate(f).model_dump() for f in factors]
    return ok(items)


@router.get("/factor/{factor_id}")
async def get_factor(factor_id: int, session: AsyncSession = Depends(get_db)):
    factor = await EmissionFactorService.get_factor(session, factor_id)
    return ok(EmissionFactorOut.model_validate(factor).model_dump())


@router.get("/factor/{factor_code}/versions")
async def get_factor_versions(factor_code: str, session: AsyncSession = Depends(get_db)):
    versions = await EmissionFactorService.get_factor_versions(session, factor_code)
    return ok([v.model_dump() for v in versions])


@router.post("/calculate")
async def calculate_emission(req: CarbonCalculationRequest, session: AsyncSession = Depends(get_db)):
    emission = await CarbonCalculationService.calculate_emission(session, req)
    return ok(CarbonEmissionOut.model_validate(emission).model_dump())


@router.post("/aggregate")
async def aggregate_emission(
    struct_id: int,
    scope: int = Query(...),
    period_type: str = Query(...),
    period_date: date = Query(...),
    session: AsyncSession = Depends(get_db),
):
    aggregate = await CarbonCalculationService.aggregate_emissions(session, struct_id, scope, period_type, period_date)
    return ok(CarbonAggregateOut.model_validate(aggregate).model_dump())


@router.get("/intensity/{struct_id}")
async def get_intensity(struct_id: int, scope: int = Query(...), session: AsyncSession = Depends(get_db)):
    intensity = await CarbonCalculationService.get_intensity(session, struct_id, scope)
    return ok(intensity.model_dump())


@router.get("/emissions")
async def query_emissions(
    struct_id: Optional[int] = Query(None),
    scope: Optional[int] = Query(None),
    start: Optional[date] = Query(None),
    end: Optional[date] = Query(None),
    session: AsyncSession = Depends(get_db),
):
    emissions = await CarbonCalculationService.query_emissions(session, struct_id, scope, start, end)
    return ok([e.model_dump() for e in emissions])


@router.get("/aggregates")
async def query_aggregates(
    struct_id: Optional[int] = Query(None),
    period_type: Optional[str] = Query(None),
    start: Optional[date] = Query(None),
    end: Optional[date] = Query(None),
    session: AsyncSession = Depends(get_db),
):
    aggregates = await CarbonCalculationService.query_aggregates(session, struct_id, period_type, start, end)
    return ok([a.model_dump() for a in aggregates])
