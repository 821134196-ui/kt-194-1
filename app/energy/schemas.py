from datetime import datetime, time
from typing import Optional

from pydantic import BaseModel


class EnergyAggregateOut(BaseModel):
    id: int
    meter_id: int
    struct_id: int
    meter_type: str
    energy_category: str
    granularity: str
    period_start: datetime
    period_end: datetime
    value: float
    unit: str

    model_config = {"from_attributes": True}


class EnergyAggregateQuery(BaseModel):
    meter_id: Optional[int] = None
    struct_id: Optional[int] = None
    meter_type: Optional[str] = None
    energy_category: Optional[str] = None
    granularity: str
    start: datetime
    end: datetime


class EnergyComparison(BaseModel):
    period_label: str
    current_value: float
    previous_value: float
    change_rate: float


class EnergyPerArea(BaseModel):
    struct_id: int
    struct_name: str
    total_value: float
    area_sqm: float
    value_per_sqm: float
    unit: str


class PeakValleyConfigCreate(BaseModel):
    campus_id: int
    season: str
    period_type: str
    start_time: time
    end_time: time


class PeakValleyConfigOut(BaseModel):
    id: int
    campus_id: int
    season: str
    period_type: str
    start_time: time
    end_time: time

    model_config = {"from_attributes": True}


class PeakValleyStat(BaseModel):
    period_type: str
    value: float
    percentage: float


class EnergyAnomalyOut(BaseModel):
    id: int
    meter_id: int
    struct_id: int
    anomaly_type: str
    detected_at: datetime
    baseline_value: float
    actual_value: float
    deviation_rate: float
    severity: str
    status: str

    model_config = {"from_attributes": True}


class EnergyAnomalyQuery(BaseModel):
    meter_id: Optional[int] = None
    struct_id: Optional[int] = None
    anomaly_type: Optional[str] = None
    severity: Optional[str] = None
    start: datetime
    end: datetime
