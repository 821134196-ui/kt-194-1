from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.response import ok
from app.database import get_db
from app.energy.models import PeakValleyConfig
from app.energy.schemas import (
    EnergyAggregateQuery,
    EnergyAnomalyQuery,
    PeakValleyConfigCreate,
    PeakValleyConfigOut,
)
from app.energy.service import EnergyAggregateService, EnergyAnomalyService

router = APIRouter()


class AggregateRequest(BaseModel):
    meter_id: int
    granularity: str
    start: datetime
    end: datetime


@router.post("/aggregate")
async def trigger_aggregate(
    body: AggregateRequest,
    session: AsyncSession = Depends(get_db),
):
    records = await EnergyAggregateService.aggregate(
        session, body.meter_id, body.granularity, body.start, body.end
    )
    return ok(data=len(records))


@router.get("/aggregates")
async def query_aggregates(
    granularity: str = Query(...),
    start: datetime = Query(...),
    end: datetime = Query(...),
    meter_id: Optional[int] = Query(None),
    struct_id: Optional[int] = Query(None),
    meter_type: Optional[str] = Query(None),
    energy_category: Optional[str] = Query(None),
    session: AsyncSession = Depends(get_db),
):
    query = EnergyAggregateQuery(
        meter_id=meter_id,
        struct_id=struct_id,
        meter_type=meter_type,
        energy_category=energy_category,
        granularity=granularity,
        start=start,
        end=end,
    )
    data = await EnergyAggregateService.query_aggregates(session, query)
    return ok(data=[d.model_dump() for d in data])


@router.get("/per-area/{struct_id}")
async def per_area(
    struct_id: int,
    start: datetime = Query(...),
    end: datetime = Query(...),
    granularity: str = Query(...),
    session: AsyncSession = Depends(get_db),
):
    data = await EnergyAggregateService.compute_per_area(
        session, struct_id, start, end, granularity
    )
    return ok(data=data.model_dump() if data else None)


@router.get("/comparison/yoy/{meter_id}")
async def comparison_yoy(
    meter_id: int,
    start: datetime = Query(...),
    end: datetime = Query(...),
    session: AsyncSession = Depends(get_db),
):
    data = await EnergyAggregateService.compute_yoy(session, meter_id, start, end)
    return ok(data=[d.model_dump() for d in data])


@router.get("/comparison/mom/{meter_id}")
async def comparison_mom(
    meter_id: int,
    start: datetime = Query(...),
    end: datetime = Query(...),
    session: AsyncSession = Depends(get_db),
):
    data = await EnergyAggregateService.compute_mom(session, meter_id, start, end)
    return ok(data=[d.model_dump() for d in data])


@router.get("/peak-valley/{meter_id}")
async def peak_valley(
    meter_id: int,
    start: datetime = Query(...),
    end: datetime = Query(...),
    session: AsyncSession = Depends(get_db),
):
    data = await EnergyAggregateService.compute_peak_valley(
        session, meter_id, start, end
    )
    return ok(data=[d.model_dump() for d in data])


@router.get("/anomaly")
async def query_anomalies(
    start: datetime = Query(...),
    end: datetime = Query(...),
    meter_id: Optional[int] = Query(None),
    struct_id: Optional[int] = Query(None),
    anomaly_type: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    session: AsyncSession = Depends(get_db),
):
    query = EnergyAnomalyQuery(
        meter_id=meter_id,
        struct_id=struct_id,
        anomaly_type=anomaly_type,
        severity=severity,
        start=start,
        end=end,
    )
    data = await EnergyAnomalyService.query_anomalies(session, query)
    return ok(data=[d.model_dump() for d in data])


@router.post("/anomaly/{anomaly_id}/resolve")
async def resolve_anomaly(
    anomaly_id: int,
    session: AsyncSession = Depends(get_db),
):
    success = await EnergyAnomalyService.resolve_anomaly(session, anomaly_id)
    return ok(data=success)


@router.post("/peak-valley-config")
async def create_peak_valley_config(
    body: PeakValleyConfigCreate,
    session: AsyncSession = Depends(get_db),
):
    config = PeakValleyConfig(
        campus_id=body.campus_id,
        season=body.season,
        period_type=body.period_type,
        start_time=body.start_time,
        end_time=body.end_time,
    )
    session.add(config)
    await session.flush()
    out = PeakValleyConfigOut.model_validate(config)
    return ok(data=out.model_dump())
