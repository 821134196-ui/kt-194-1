from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.response import ok
from app.database import get_db
from app.gateway.schemas import (
    TelemetryBatchUpload,
    TelemetryBackfill,
    MeterOnlineStatusOut,
    DataQualityReport,
)
from app.gateway.service import GatewayService

router = APIRouter()


@router.post("/telemetry")
async def upload_telemetry(
    batch: TelemetryBatchUpload,
    session: AsyncSession = Depends(get_db),
):
    count = await GatewayService.upload_telemetry(session, batch)
    return ok(data={"count": count})


@router.post("/telemetry/backfill")
async def backfill_telemetry(
    data: TelemetryBackfill,
    session: AsyncSession = Depends(get_db),
):
    count = await GatewayService.backfill_telemetry(session, data)
    return ok(data={"count": count})


@router.get("/online-status/{meter_id}")
async def get_online_status(
    meter_id: int,
    session: AsyncSession = Depends(get_db),
):
    from sqlalchemy import select
    from app.gateway.models import MeterOnlineStatus

    result = await session.execute(
        select(MeterOnlineStatus).where(MeterOnlineStatus.meter_id == meter_id)
    )
    status_row = result.scalar_one_or_none()
    if not status_row:
        from app.common.errors import ErrorCode
        from app.common.exceptions import NotFoundError
        raise NotFoundError(
            error_code=ErrorCode.GATEWAY_METER_OFFLINE,
            detail=f"仪表 {meter_id} 无在线状态记录",
        )
    return ok(data=MeterOnlineStatusOut.model_validate(status_row).model_dump())


@router.get("/quality-report/{meter_id}")
async def get_quality_report(
    meter_id: int,
    start: datetime = Query(...),
    end: datetime = Query(...),
    session: AsyncSession = Depends(get_db),
):
    report = await GatewayService.get_quality_report(session, meter_id, start, end)
    return ok(data=report.model_dump())
