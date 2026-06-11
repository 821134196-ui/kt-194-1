from datetime import datetime, timedelta

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.errors import ErrorCode
from app.common.exceptions import InvalidParamError, NotFoundError
from app.gateway.models import TelemetryRaw, MeterOnlineStatus
from app.gateway.schemas import TelemetryBatchUpload, TelemetryBackfill, DataQualityReport


class GatewayService:
    @staticmethod
    async def upload_telemetry(session: AsyncSession, batch: TelemetryBatchUpload) -> int:
        from app.building.models import MeterPoint

        count = 0
        now = datetime.utcnow()
        for item in batch.items:
            result = await session.execute(
                select(MeterPoint.id).where(MeterPoint.meter_code == item.meter_code)
            )
            meter_id_row = result.first()
            if not meter_id_row:
                continue
            meter_id = meter_id_row[0]
            row = TelemetryRaw(
                meter_id=meter_id,
                meter_code=item.meter_code,
                meter_type=item.meter_type,
                timestamp=item.timestamp,
                value=item.value,
                quality_flag=item.quality_flag,
                source=batch.source,
                received_at=now,
            )
            session.add(row)
            count += 1
        await session.flush()
        return count

    @staticmethod
    async def backfill_telemetry(session: AsyncSession, data: TelemetryBackfill) -> int:
        from app.building.models import MeterPoint

        now = datetime.utcnow()
        cutoff = now - timedelta(days=90)
        for entry in data.data:
            ts = entry.get("timestamp")
            if ts is not None and isinstance(ts, str):
                ts = datetime.fromisoformat(ts)
            if ts is not None and ts < cutoff:
                raise InvalidParamError(
                    error_code=ErrorCode.GATEWAY_BACKFILL_RANGE_EXCEEDED,
                    detail="补传数据时间范围超过90天",
                )

        result = await session.execute(
            select(MeterPoint.id).where(MeterPoint.meter_code == data.meter_code)
        )
        meter_id_row = result.first()
        if not meter_id_row:
            raise NotFoundError(
                error_code=ErrorCode.BUILDING_METER_NOT_FOUND,
                detail=f"计量点 {data.meter_code} 不存在",
            )
        meter_id = meter_id_row[0]

        count = 0
        for entry in data.data:
            ts = entry.get("timestamp")
            if ts is not None and isinstance(ts, str):
                ts = datetime.fromisoformat(ts)
            val = entry.get("value")
            row = TelemetryRaw(
                meter_id=meter_id,
                meter_code=data.meter_code,
                meter_type=data.meter_type,
                timestamp=ts,
                value=val,
                quality_flag="good",
                source="backfill",
                received_at=now,
            )
            session.add(row)
            count += 1
        await session.flush()
        return count

    @staticmethod
    async def update_online_status(session: AsyncSession, meter_id: int):
        now = datetime.utcnow()
        result = await session.execute(
            select(MeterOnlineStatus).where(MeterOnlineStatus.meter_id == meter_id)
        )
        status_row = result.scalar_one_or_none()
        if status_row:
            status_row.last_seen_at = now
            status_row.status = "online"
            status_row.updated_at = now
        else:
            status_row = MeterOnlineStatus(
                meter_id=meter_id,
                last_seen_at=now,
                status="online",
                updated_at=now,
            )
            session.add(status_row)
        await session.flush()

    @staticmethod
    async def get_quality_report(
        session: AsyncSession, meter_id: int, start: datetime, end: datetime
    ) -> DataQualityReport:
        query = (
            select(
                TelemetryRaw.quality_flag,
                func.count().label("cnt"),
            )
            .where(
                TelemetryRaw.meter_id == meter_id,
                TelemetryRaw.timestamp >= start,
                TelemetryRaw.timestamp <= end,
            )
            .group_by(TelemetryRaw.quality_flag)
        )
        result = await session.execute(query)
        rows = result.all()

        counts = {"good": 0, "suspect": 0, "bad": 0, "missing": 0}
        for row in rows:
            flag = row.quality_flag
            if flag in counts:
                counts[flag] = row.cnt

        total = sum(counts.values())
        good_rate = counts["good"] / total if total > 0 else 0.0

        return DataQualityReport(
            meter_id=meter_id,
            total_count=total,
            good_count=counts["good"],
            suspect_count=counts["suspect"],
            bad_count=counts["bad"],
            missing_count=counts["missing"],
            good_rate=round(good_rate, 4),
        )
