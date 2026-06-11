from datetime import datetime, date

from sqlalchemy import Float, String, Date, Boolean, Integer, Index, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class EmissionFactor(Base):
    __tablename__ = "emission_factor"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    factor_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    scope: Mapped[int] = mapped_column(Integer, nullable=False)
    fuel_type: Mapped[str] = mapped_column(String(64), nullable=False)
    region: Mapped[str] = mapped_column(String(64), nullable=False)
    factor_value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(64), nullable=False)
    version: Mapped[str] = mapped_column(String(32), nullable=False)
    valid_from: Mapped[date] = mapped_column(Date, nullable=False)
    valid_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    source: Mapped[str] = mapped_column(String(256), nullable=False, default="")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        Index("ix_emission_factor_lookup", "scope", "fuel_type", "region", "valid_from", "valid_to"),
    )


class CarbonEmission(Base):
    __tablename__ = "carbon_emission"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    struct_id: Mapped[int] = mapped_column(Integer, nullable=False)
    factor_id: Mapped[int] = mapped_column(Integer, ForeignKey("emission_factor.id"), nullable=False)
    scope: Mapped[int] = mapped_column(Integer, nullable=False)
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)
    consumption_value: Mapped[float] = mapped_column(Float, nullable=False)
    consumption_unit: Mapped[str] = mapped_column(String(64), nullable=False)
    emission_value: Mapped[float] = mapped_column(Float, nullable=False)
    calculation_remark: Mapped[str] = mapped_column(String(2048), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    __table_args__ = (
        Index("ix_carbon_emission_struct_period", "struct_id", "scope", "period_start"),
    )


class CarbonAggregate(Base):
    __tablename__ = "carbon_aggregate"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    struct_id: Mapped[int] = mapped_column(Integer, nullable=False)
    scope: Mapped[int] = mapped_column(Integer, nullable=False)
    period_type: Mapped[str] = mapped_column(String(16), nullable=False)
    period_date: Mapped[date] = mapped_column(Date, nullable=False)
    total_emission: Mapped[float] = mapped_column(Float, nullable=False)
    emission_intensity: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    area_sqm: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    __table_args__ = (
        Index("ix_carbon_agg_struct_period", "struct_id", "period_type", "period_date", unique=True),
    )
