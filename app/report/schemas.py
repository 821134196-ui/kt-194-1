from datetime import date, datetime

from pydantic import BaseModel


class ReportTemplateCreate(BaseModel):
    template_code: str
    name: str
    report_type: str
    description: str | None = None
    template_config: str


class ReportTemplateOut(BaseModel):
    id: int
    template_code: str
    name: str
    report_type: str
    description: str | None
    template_config: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ReportTaskCreate(BaseModel):
    template_id: int
    struct_id: int | None = None
    period_start: date
    period_end: date
    format: str = "excel"


class ReportTaskOut(BaseModel):
    id: int
    template_id: int
    struct_id: int | None
    period_start: date
    period_end: date
    format: str
    status: str
    file_path: str | None
    error_message: str | None
    created_at: datetime
    completed_at: datetime | None

    model_config = {"from_attributes": True}


class BmsIntegrationCreate(BaseModel):
    name: str
    bms_type: str
    api_endpoint: str
    auth_type: str
    auth_config: str | None = None
    sync_interval_minutes: int = 60


class BmsIntegrationOut(BaseModel):
    id: int
    name: str
    bms_type: str
    api_endpoint: str
    auth_type: str
    sync_interval_minutes: int
    is_active: bool
    last_sync_at: datetime | None

    model_config = {"from_attributes": True}


class BmsDataQuery(BaseModel):
    bms_id: int
    data_type: str
    start: datetime
    end: datetime


class RegulatoryReportRequest(BaseModel):
    report_type: str
    period_start: date
    period_end: date
    struct_id: int | None = None


class EsgMetric(BaseModel):
    category: str
    indicator: str
    value: float
    unit: str
    period: str
