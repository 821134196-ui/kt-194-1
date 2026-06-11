from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import delete, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.energy.models import (
    AnomalyStatus,
    AnomalyType,
    EnergyAggregate,
    EnergyAnomaly,
    Granularity,
    PeakValleyConfig,
    Severity,
)
from app.energy.schemas import (
    EnergyAggregateOut,
    EnergyAggregateQuery,
    EnergyAnomalyOut,
    EnergyAnomalyQuery,
    EnergyComparison,
    EnergyPerArea,
    PeakValleyStat,
)

GRANULARITY_TRUNC = {
    "15min": "interval '15 minutes'",
    "hour": "interval '1 hour'",
    "day": "interval '1 day'",
    "month": "interval '1 month'",
}


class EnergyAggregateService:
    @staticmethod
    async def aggregate(
        session: AsyncSession,
        meter_id: int,
        granularity: str,
        start: datetime,
        end: datetime,
    ):
        bucket_expr = {
            "15min": "date_trunc('hour', ts) + date_part('minute', ts)::int / 15 * interval '15 min'",
            "hour": "date_trunc('hour', ts)",
            "day": "date_trunc('day', ts)",
            "month": "date_trunc('month', ts)",
        }

        trunc = bucket_expr.get(granularity)
        if not trunc:
            return []

        sql = text(f"""
            SELECT
                {trunc} AS period_start,
                SUM(value) AS agg_value,
                meter_type,
                energy_category,
                struct_id,
                unit
            FROM telemetry_raw
            WHERE meter_id = :meter_id
              AND "timestamp" >= :start
              AND "timestamp" < :end
            GROUP BY period_start, meter_type, energy_category, struct_id, unit
            ORDER BY period_start
        """)

        result = await session.execute(
            sql, {"meter_id": meter_id, "start": start, "end": end}
        )
        rows = result.fetchall()

        duration_map = {
            "15min": timedelta(minutes=15),
            "hour": timedelta(hours=1),
            "day": timedelta(days=1),
            "month": timedelta(days=30),
        }
        delta = duration_map[granularity]

        await session.execute(
            delete(EnergyAggregate).where(
                EnergyAggregate.meter_id == meter_id,
                EnergyAggregate.granularity == granularity,
                EnergyAggregate.period_start >= start,
                EnergyAggregate.period_start < end,
            )
        )

        records = []
        for row in rows:
            period_start = row.period_start
            period_end = period_start + delta
            agg = EnergyAggregate(
                meter_id=meter_id,
                struct_id=row.struct_id,
                meter_type=row.meter_type,
                energy_category=row.energy_category,
                granularity=granularity,
                period_start=period_start,
                period_end=period_end,
                value=row.agg_value,
                unit=row.unit,
            )
            session.add(agg)
            records.append(agg)

        await session.flush()
        return records

    @staticmethod
    async def query_aggregates(
        session: AsyncSession, query: EnergyAggregateQuery
    ) -> list[EnergyAggregateOut]:
        stmt = select(EnergyAggregate).where(
            EnergyAggregate.granularity == query.granularity,
            EnergyAggregate.period_start >= query.start,
            EnergyAggregate.period_end <= query.end,
        )
        if query.meter_id is not None:
            stmt = stmt.where(EnergyAggregate.meter_id == query.meter_id)
        if query.struct_id is not None:
            stmt = stmt.where(EnergyAggregate.struct_id == query.struct_id)
        if query.meter_type is not None:
            stmt = stmt.where(EnergyAggregate.meter_type == query.meter_type)
        if query.energy_category is not None:
            stmt = stmt.where(EnergyAggregate.energy_category == query.energy_category)

        stmt = stmt.order_by(EnergyAggregate.period_start)
        result = await session.execute(stmt)
        rows = result.scalars().all()
        return [EnergyAggregateOut.model_validate(r) for r in rows]

    @staticmethod
    async def compute_per_area(
        session: AsyncSession,
        struct_id: int,
        start: datetime,
        end: datetime,
        granularity: str,
    ) -> Optional[EnergyPerArea]:
        stmt = select(
            func.sum(EnergyAggregate.value).label("total_value"),
            EnergyAggregate.unit,
        ).where(
            EnergyAggregate.struct_id == struct_id,
            EnergyAggregate.granularity == granularity,
            EnergyAggregate.period_start >= start,
            EnergyAggregate.period_end <= end,
        )
        result = await session.execute(stmt)
        row = result.one_or_none()
        if not row or row.total_value is None:
            return None

        struct_sql = text(
            "SELECT name, area_sqm FROM building_struct WHERE id = :struct_id"
        )
        struct_result = await session.execute(
            struct_sql, {"struct_id": struct_id}
        )
        struct_row = struct_result.one_or_none()
        if not struct_row:
            return None

        area = struct_row.area_sqm or 0
        value_per_sqm = row.total_value / area if area > 0 else 0

        return EnergyPerArea(
            struct_id=struct_id,
            struct_name=struct_row.name,
            total_value=row.total_value,
            area_sqm=area,
            value_per_sqm=value_per_sqm,
            unit=row.unit or "",
        )

    @staticmethod
    async def compute_yoy(
        session: AsyncSession, meter_id: int, start: datetime, end: datetime
    ) -> list[EnergyComparison]:
        stmt = select(
            func.date_trunc("month", EnergyAggregate.period_start).label("month"),
            func.sum(EnergyAggregate.value).label("total_value"),
        ).where(
            EnergyAggregate.meter_id == meter_id,
            EnergyAggregate.granularity == Granularity.day.value,
            EnergyAggregate.period_start >= start,
            EnergyAggregate.period_end <= end,
        ).group_by("month").order_by("month")

        current_result = await session.execute(stmt)
        current_rows = current_result.fetchall()

        prev_start = start - timedelta(days=365)
        prev_end = end - timedelta(days=365)
        prev_stmt = select(
            func.date_trunc("month", EnergyAggregate.period_start).label("month"),
            func.sum(EnergyAggregate.value).label("total_value"),
        ).where(
            EnergyAggregate.meter_id == meter_id,
            EnergyAggregate.granularity == Granularity.day.value,
            EnergyAggregate.period_start >= prev_start,
            EnergyAggregate.period_end <= prev_end,
        ).group_by("month").order_by("month")

        prev_result = await session.execute(prev_stmt)
        prev_rows = prev_result.fetchall()

        prev_map = {row.month: row.total_value for row in prev_rows}

        comparisons = []
        for row in current_rows:
            prev_month = row.month - timedelta(days=365)
            prev_value = prev_map.get(prev_month, 0)
            change_rate = (
                (row.total_value - prev_value) / prev_value
                if prev_value > 0
                else 0.0
            )
            comparisons.append(
                EnergyComparison(
                    period_label=row.month.strftime("%Y-%m"),
                    current_value=row.total_value,
                    previous_value=prev_value,
                    change_rate=round(change_rate, 4),
                )
            )
        return comparisons

    @staticmethod
    async def compute_mom(
        session: AsyncSession, meter_id: int, start: datetime, end: datetime
    ) -> list[EnergyComparison]:
        duration = end - start
        prev_start = start - duration
        prev_end = start

        current_stmt = select(
            func.date_trunc("day", EnergyAggregate.period_start).label("day"),
            func.sum(EnergyAggregate.value).label("total_value"),
        ).where(
            EnergyAggregate.meter_id == meter_id,
            EnergyAggregate.granularity == Granularity.hour.value,
            EnergyAggregate.period_start >= start,
            EnergyAggregate.period_end <= end,
        ).group_by("day").order_by("day")

        current_result = await session.execute(current_stmt)
        current_rows = current_result.fetchall()

        prev_stmt = select(
            func.date_trunc("day", EnergyAggregate.period_start).label("day"),
            func.sum(EnergyAggregate.value).label("total_value"),
        ).where(
            EnergyAggregate.meter_id == meter_id,
            EnergyAggregate.granularity == Granularity.hour.value,
            EnergyAggregate.period_start >= prev_start,
            EnergyAggregate.period_end < prev_end,
        ).group_by("day").order_by("day")

        prev_result = await session.execute(prev_stmt)
        prev_rows = prev_result.fetchall()

        prev_map = {row.day: row.total_value for row in prev_rows}

        comparisons = []
        for row in current_rows:
            prev_day = row.day - duration
            prev_value = prev_map.get(prev_day, 0)
            change_rate = (
                (row.total_value - prev_value) / prev_value
                if prev_value > 0
                else 0.0
            )
            comparisons.append(
                EnergyComparison(
                    period_label=row.day.strftime("%Y-%m-%d"),
                    current_value=row.total_value,
                    previous_value=prev_value,
                    change_rate=round(change_rate, 4),
                )
            )
        return comparisons

    @staticmethod
    async def compute_peak_valley(
        session: AsyncSession, meter_id: int, start: datetime, end: datetime
    ) -> list[PeakValleyStat]:
        config_stmt = select(PeakValleyConfig)
        configs = (await session.execute(config_stmt)).scalars().all()
        if not configs:
            return []

        hourly_stmt = select(
            func.extract("hour", EnergyAggregate.period_start).label("hour"),
            func.sum(EnergyAggregate.value).label("total_value"),
        ).where(
            EnergyAggregate.meter_id == meter_id,
            EnergyAggregate.granularity == Granularity.hour.value,
            EnergyAggregate.period_start >= start,
            EnergyAggregate.period_end <= end,
        ).group_by("hour")

        hourly_result = await session.execute(hourly_stmt)
        hourly_rows = hourly_result.fetchall()
        hourly_map = {int(row.hour): row.total_value for row in hourly_rows}

        period_totals = {}
        total_value = 0.0
        for config in configs:
            pt = config.period_type
            if pt not in period_totals:
                period_totals[pt] = 0.0

            start_h = config.start_time.hour
            end_h = config.end_time.hour
            if end_h == 0:
                end_h = 24

            for h in range(start_h, end_h):
                if h == 24:
                    val = hourly_map.get(0, 0)
                else:
                    val = hourly_map.get(h, 0)
                period_totals[pt] += val
                total_value += val

        stats = []
        for pt, value in period_totals.items():
            percentage = (value / total_value * 100) if total_value > 0 else 0
            stats.append(
                PeakValleyStat(
                    period_type=pt,
                    value=round(value, 4),
                    percentage=round(percentage, 2),
                )
            )
        return stats


class EnergyAnomalyService:
    @staticmethod
    async def detect_anomalies(
        session: AsyncSession, meter_id: int, start: datetime, end: datetime
    ) -> list[EnergyAnomaly]:
        sql = text("""
            SELECT
                date_trunc('day', "timestamp") AS day,
                SUM(value) AS day_value,
                EXTRACT(HOUR FROM "timestamp") AS hour
            FROM telemetry_raw
            WHERE meter_id = :meter_id
              AND "timestamp" >= :start
              AND "timestamp" < :end
            GROUP BY day, hour
            ORDER BY day
        """)
        result = await session.execute(sql, {"meter_id": meter_id, "start": start, "end": end})
        rows = result.fetchall()

        daily_values = {}
        hourly_values = {}
        for row in rows:
            day = row.day
            hour = int(row.hour) if row.hour is not None else 0
            if day not in daily_values:
                daily_values[day] = 0.0
            daily_values[day] += row.day_value or 0
            if day not in hourly_values:
                hourly_values[day] = {}
            hourly_values[day][hour] = row.day_value or 0

        if not daily_values:
            return []

        days = sorted(daily_values.keys())
        avg_daily = sum(daily_values.values()) / len(days) if days else 0

        anomalies = []

        for day in days:
            day_value = daily_values[day]
            if avg_daily > 0 and day_value > avg_daily * 1.5:
                anomalies.append(
                    EnergyAnomaly(
                        meter_id=meter_id,
                        struct_id=0,
                        anomaly_type=AnomalyType.sudden_increase.value,
                        detected_at=datetime.utcnow(),
                        baseline_value=avg_daily,
                        actual_value=day_value,
                        deviation_rate=round((day_value - avg_daily) / avg_daily, 4),
                        severity=Severity.high.value
                        if day_value > avg_daily * 2
                        else Severity.medium.value,
                        status=AnomalyStatus.detected.value,
                    )
                )

            if avg_daily > 0 and day_value == 0:
                anomalies.append(
                    EnergyAnomaly(
                        meter_id=meter_id,
                        struct_id=0,
                        anomaly_type=AnomalyType.zero_consumption.value,
                        detected_at=datetime.utcnow(),
                        baseline_value=avg_daily,
                        actual_value=0,
                        deviation_rate=-1.0,
                        severity=Severity.high.value,
                        status=AnomalyStatus.detected.value,
                    )
                )

            night_value = 0.0
            if day in hourly_values:
                for h in range(22, 24):
                    night_value += hourly_values[day].get(h, 0)
                for h in range(0, 6):
                    night_value += hourly_values[day].get(h, 0)

            if avg_daily > 0 and night_value > avg_daily * 0.2:
                anomalies.append(
                    EnergyAnomaly(
                        meter_id=meter_id,
                        struct_id=0,
                        anomaly_type=AnomalyType.leakage.value,
                        detected_at=datetime.utcnow(),
                        baseline_value=avg_daily * 0.2,
                        actual_value=night_value,
                        deviation_rate=round(
                            (night_value - avg_daily * 0.2) / (avg_daily * 0.2), 4
                        ),
                        severity=Severity.low.value
                        if night_value < avg_daily * 0.4
                        else Severity.medium.value,
                        status=AnomalyStatus.detected.value,
                    )
                )

        for a in anomalies:
            session.add(a)
        await session.flush()
        return anomalies

    @staticmethod
    async def query_anomalies(
        session: AsyncSession, query: EnergyAnomalyQuery
    ) -> list[EnergyAnomalyOut]:
        stmt = select(EnergyAnomaly).where(
            EnergyAnomaly.detected_at >= query.start,
            EnergyAnomaly.detected_at <= query.end,
        )
        if query.meter_id is not None:
            stmt = stmt.where(EnergyAnomaly.meter_id == query.meter_id)
        if query.struct_id is not None:
            stmt = stmt.where(EnergyAnomaly.struct_id == query.struct_id)
        if query.anomaly_type is not None:
            stmt = stmt.where(EnergyAnomaly.anomaly_type == query.anomaly_type)
        if query.severity is not None:
            stmt = stmt.where(EnergyAnomaly.severity == query.severity)

        stmt = stmt.order_by(EnergyAnomaly.detected_at.desc())
        result = await session.execute(stmt)
        rows = result.scalars().all()
        return [EnergyAnomalyOut.model_validate(r) for r in rows]

    @staticmethod
    async def resolve_anomaly(session: AsyncSession, anomaly_id: int) -> bool:
        stmt = select(EnergyAnomaly).where(EnergyAnomaly.id == anomaly_id)
        result = await session.execute(stmt)
        anomaly = result.scalar_one_or_none()
        if not anomaly:
            return False
        anomaly.status = AnomalyStatus.resolved.value
        anomaly.resolved_at = datetime.utcnow()
        await session.flush()
        return True
