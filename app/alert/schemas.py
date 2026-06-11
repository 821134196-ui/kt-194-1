from datetime import datetime

from pydantic import BaseModel, Field


class AlertRuleCreate(BaseModel):
    rule_code: str
    name: str
    rule_type: str
    meter_type: str
    energy_category: str | None = None
    metric: str
    condition: str
    threshold_value: float
    threshold_value2: float | None = None
    unit: str
    severity: str
    cooldown_minutes: int = 60
    is_active: bool = True


class AlertRuleUpdate(BaseModel):
    name: str | None = None
    threshold_value: float | None = None
    threshold_value2: float | None = None
    severity: str | None = None
    cooldown_minutes: int | None = None
    is_active: bool | None = None


class AlertRuleOut(BaseModel):
    id: int
    rule_code: str
    name: str
    rule_type: str
    meter_type: str
    energy_category: str | None
    metric: str
    condition: str
    threshold_value: float
    threshold_value2: float | None
    unit: str
    severity: str
    cooldown_minutes: int
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class AlertRecordOut(BaseModel):
    id: int
    rule_id: int
    meter_id: int
    struct_id: int
    alert_value: float
    threshold_value: float
    severity: str
    status: str
    fired_at: datetime
    acknowledged_at: datetime | None
    resolved_at: datetime | None
    remark: str | None

    model_config = {"from_attributes": True}


class AlertRecordQuery(BaseModel):
    rule_id: int | None = None
    meter_id: int | None = None
    status: str | None = None
    severity: str | None = None
    start: datetime
    end: datetime


class EnergySavingRuleCreate(BaseModel):
    rule_code: str
    name: str
    description: str
    trigger_condition: str
    suggestion: str
    priority: str
    is_active: bool = True


class EnergySavingRuleOut(BaseModel):
    id: int
    rule_code: str
    name: str
    description: str
    trigger_condition: str
    suggestion: str
    priority: str
    is_active: bool

    model_config = {"from_attributes": True}


class ControlCommandCreate(BaseModel):
    target_device_id: int
    command_type: str
    payload: str


class ControlCommandOut(BaseModel):
    id: int
    target_device_id: int
    command_type: str
    payload: str
    status: str
    sent_at: datetime | None
    acknowledged_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}
