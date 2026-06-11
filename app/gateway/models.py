from datetime import datetime

from sqlalchemy import Float, Index, Integer, String, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class TelemetryRaw(Base):
    __tablename__ = "telemetry_raw"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    meter_id: Mapped[int] = mapped_column(Integer, nullable=False)
    meter_code: Mapped[str] = mapped_column(String(64), nullable=False)
    meter_type: Mapped[str] = mapped_column(String(16), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    quality_flag: Mapped[str] = mapped_column(String(16), nullable=False, default="good")
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="http")
    received_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)

    __table_args__ = (
        Index("ix_telemetry_raw_meter_ts", "meter_id", "timestamp"),
    )


class MeterOnlineStatus(Base):
    __tablename__ = "meter_online_status"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    meter_id: Mapped[int] = mapped_column(Integer, nullable=False, unique=True)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="unknown")
    offline_threshold_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
