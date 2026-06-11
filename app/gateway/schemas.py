from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel


class MeterType(str, Enum):
    electric = "electric"
    water = "water"
    gas = "gas"
    heat = "heat"


class QualityFlag(str, Enum):
    good = "good"
    suspect = "suspect"
    bad = "bad"
    missing = "missing"


class SourceType(str, Enum):
    mqtt = "mqtt"
    http = "http"
    backfill = "backfill"


class TelemetryUpload(BaseModel):
    meter_code: str
    meter_type: str
    timestamp: datetime
    value: float
    quality_flag: str = "good"


class TelemetryBatchUpload(BaseModel):
    items: list[TelemetryUpload]
    source: str = "http"


class TelemetryBackfill(BaseModel):
    meter_code: str
    meter_type: str
    data: list[dict]
    reason: Optional[str] = None


class TelemetryRawOut(BaseModel):
    id: int
    meter_id: int
    meter_code: str
    meter_type: str
    timestamp: datetime
    value: float
    quality_flag: str
    source: str
    received_at: datetime

    model_config = {"from_attributes": True}


class MeterOnlineStatusOut(BaseModel):
    id: int
    meter_id: int
    last_seen_at: datetime
    status: str
    offline_threshold_minutes: int

    model_config = {"from_attributes": True}


class DataQualityReport(BaseModel):
    meter_id: int
    total_count: int
    good_count: int
    suspect_count: int
    bad_count: int
    missing_count: int
    good_rate: float
