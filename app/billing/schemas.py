from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel


class TenantCreate(BaseModel):
    tenant_code: str
    tenant_name: str
    struct_id: int
    area_sqm: float
    contact_person: Optional[str] = None
    contact_phone: Optional[str] = None


class TenantUpdate(BaseModel):
    tenant_name: Optional[str] = None
    area_sqm: Optional[float] = None
    contact_person: Optional[str] = None
    contact_phone: Optional[str] = None
    status: Optional[str] = None


class TenantOut(BaseModel):
    id: int
    tenant_code: str
    tenant_name: str
    struct_id: int
    area_sqm: float
    contact_person: Optional[str] = None
    contact_phone: Optional[str] = None
    status: str

    model_config = {"from_attributes": True}


class SplitRuleCreate(BaseModel):
    rule_code: str
    name: str
    split_strategy: str
    campus_id: int
    meter_type: str
    ratio_config: str
    period_type: str
    is_active: bool = True


class SplitRuleUpdate(BaseModel):
    name: Optional[str] = None
    ratio_config: Optional[str] = None
    is_active: Optional[bool] = None


class SplitRuleOut(BaseModel):
    id: int
    rule_code: str
    name: str
    split_strategy: str
    campus_id: int
    meter_type: str
    ratio_config: Optional[str] = None
    period_type: str
    is_active: bool

    model_config = {"from_attributes": True}


class BillGenerationRequest(BaseModel):
    split_rule_id: int
    period_start: date
    period_end: date


class BillOut(BaseModel):
    id: int
    tenant_id: int
    split_rule_id: int
    meter_type: str
    period_start: date
    period_end: date
    total_consumption: float
    total_amount: Optional[float] = None
    split_ratio: float
    split_consumption: float
    split_amount: Optional[float] = None
    unit: str
    status: str
    calculation_detail: Optional[str] = None
    issued_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class DisputeCreate(BaseModel):
    bill_id: int
    reason: str


class DisputeOut(BaseModel):
    id: int
    bill_id: int
    tenant_id: int
    reason: str
    status: str
    resolved_by: Optional[str] = None
    resolved_at: Optional[datetime] = None
    resolution: Optional[str] = None

    model_config = {"from_attributes": True}
