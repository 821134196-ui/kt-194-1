import enum
from datetime import datetime, time

from sqlalchemy import Float, Index, String, Time
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class MeterType(str, enum.Enum):
    electric = "electric"
    water = "water"
    gas = "gas"
    heat = "heat"


class EnergyCategory(str, enum.Enum):
    hvac = "hvac"
    lighting = "lighting"
    power = "power"
    other = "other"


class Granularity(str, enum.Enum):
    fifteen_min = "15min"
    hour = "hour"
    day = "day"
    month = "month"


class Season(str, enum.Enum):
    summer = "summer"
    winter = "winter"
    transition = "transition"


class PeriodType(str, enum.Enum):
    peak = "peak"
    valley = "valley"
    flat = "flat"


class AnomalyType(str, enum.Enum):
    sudden_increase = "sudden_increase"
    zero_consumption = "zero_consumption"
    leakage = "leakage"


class Severity(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"


class AnomalyStatus(str, enum.Enum):
    detected = "detected"
    confirmed = "confirmed"
    resolved = "resolved"
    ignored = "ignored"


class EnergyAggregate(Base):
    __tablename__ = "energy_aggregate"

    id: Mapped[int] = mapped_column(primary_key=True)
    meter_id: Mapped[int] = mapped_column(nullable=False)
    struct_id: Mapped[int] = mapped_column(nullable=False)
    meter_type: Mapped[str] = mapped_column(String(20), nullable=False)
    energy_category: Mapped[str] = mapped_column(String(20), nullable=False)
    granularity: Mapped[str] = mapped_column(String(10), nullable=False)
    period_start: Mapped[datetime] = mapped_column(nullable=False)
    period_end: Mapped[datetime] = mapped_column(nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(20), nullable=False)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    __table_args__ = (
        Index(
            "ix_energy_agg_meter_gran_period",
            "meter_id",
            "granularity",
            "period_start",
            unique=True,
        ),
    )


class PeakValleyConfig(Base):
    __tablename__ = "peak_valley_config"

    id: Mapped[int] = mapped_column(primary_key=True)
    campus_id: Mapped[int] = mapped_column(nullable=False)
    season: Mapped[str] = mapped_column(String(20), nullable=False)
    period_type: Mapped[str] = mapped_column(String(20), nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(default=datetime.utcnow, onupdate=datetime.utcnow)


class EnergyAnomaly(Base):
    __tablename__ = "energy_anomaly"

    id: Mapped[int] = mapped_column(primary_key=True)
    meter_id: Mapped[int] = mapped_column(nullable=False)
    struct_id: Mapped[int] = mapped_column(nullable=False)
    anomaly_type: Mapped[str] = mapped_column(String(30), nullable=False)
    detected_at: Mapped[datetime] = mapped_column(nullable=False)
    baseline_value: Mapped[float] = mapped_column(Float, nullable=False)
    actual_value: Mapped[float] = mapped_column(Float, nullable=False)
    deviation_rate: Mapped[float] = mapped_column(Float, nullable=False)
    severity: Mapped[str] = mapped_column(String(10), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="detected")
    resolved_at: Mapped[datetime | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
