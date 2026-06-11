import datetime
import enum

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.database import Base


class TenantStatus(str, enum.Enum):
    active = "active"
    inactive = "inactive"


class SplitStrategy(str, enum.Enum):
    by_area = "by_area"
    by_usage = "by_usage"
    by_ratio = "by_ratio"


class BillingMeterType(str, enum.Enum):
    electric = "electric"
    water = "water"
    gas = "gas"
    heat = "heat"


class PeriodType(str, enum.Enum):
    month = "month"
    quarter = "quarter"
    year = "year"


class BillStatus(str, enum.Enum):
    draft = "draft"
    issued = "issued"
    paid = "paid"
    disputed = "disputed"


class DisputeStatus(str, enum.Enum):
    open = "open"
    investigating = "investigating"
    resolved = "resolved"
    rejected = "rejected"


class Tenant(Base):
    __tablename__ = "tenant"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_code = Column(String(64), unique=True, nullable=False)
    tenant_name = Column(String(128), nullable=False)
    struct_id = Column(Integer, ForeignKey("building_struct.id"), nullable=False)
    area_sqm = Column(Float, nullable=False)
    contact_person = Column(String(64), nullable=True)
    contact_phone = Column(String(32), nullable=True)
    status = Column(String(20), default=TenantStatus.active, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow, nullable=False)

    struct = relationship("BuildingStruct", lazy="selectin")


class SplitRule(Base):
    __tablename__ = "split_rule"

    id = Column(Integer, primary_key=True, autoincrement=True)
    rule_code = Column(String(64), unique=True, nullable=False)
    name = Column(String(128), nullable=False)
    split_strategy = Column(String(20), nullable=False)
    campus_id = Column(Integer, nullable=False)
    meter_type = Column(String(20), nullable=False)
    ratio_config = Column(String(2048), nullable=True)
    period_type = Column(String(20), nullable=False)
    is_active = Column(Integer, default=1, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow, nullable=False)


class Bill(Base):
    __tablename__ = "bill"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenant.id"), nullable=False)
    split_rule_id = Column(Integer, ForeignKey("split_rule.id"), nullable=False)
    meter_type = Column(String(20), nullable=False)
    period_start = Column(DateTime, nullable=False)
    period_end = Column(DateTime, nullable=False)
    total_consumption = Column(Float, nullable=False)
    total_amount = Column(Float, nullable=True)
    split_ratio = Column(Float, nullable=False)
    split_consumption = Column(Float, nullable=False)
    split_amount = Column(Float, nullable=True)
    unit = Column(String(20), nullable=False)
    status = Column(String(20), default=BillStatus.draft, nullable=False)
    calculation_detail = Column(String(4096), nullable=True)
    issued_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    tenant = relationship("Tenant", lazy="selectin")
    split_rule = relationship("SplitRule", lazy="selectin")


class DisputeTicket(Base):
    __tablename__ = "dispute_ticket"

    id = Column(Integer, primary_key=True, autoincrement=True)
    bill_id = Column(Integer, ForeignKey("bill.id"), nullable=False)
    tenant_id = Column(Integer, nullable=False)
    reason = Column(String(1024), nullable=False)
    status = Column(String(20), default=DisputeStatus.open, nullable=False)
    resolved_by = Column(String(64), nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    resolution = Column(String(1024), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    bill = relationship("Bill", lazy="selectin")
