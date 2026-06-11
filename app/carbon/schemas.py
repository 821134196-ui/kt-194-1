from datetime import date

from pydantic import BaseModel, Field


class EmissionFactorCreate(BaseModel):
    factor_code: str
    name: str
    scope: int = Field(ge=1, le=2)
    fuel_type: str
    region: str
    factor_value: float
    unit: str
    version: str
    valid_from: date
    valid_to: date | None = None
    source: str = ""


class EmissionFactorUpdate(BaseModel):
    name: str | None = None
    factor_value: float | None = None
    unit: str | None = None
    valid_to: date | None = None
    source: str | None = None
    is_active: bool | None = None


class EmissionFactorOut(BaseModel):
    id: int
    factor_code: str
    name: str
    scope: int
    fuel_type: str
    region: str
    factor_value: float
    unit: str
    version: str
    valid_from: date
    valid_to: date | None
    source: str
    is_active: bool
    created_at: str

    model_config = {"from_attributes": True}


class CarbonCalculationRequest(BaseModel):
    struct_id: int
    scope: int = Field(ge=1, le=2)
    fuel_type: str
    region: str
    period_start: date
    period_end: date


class CarbonEmissionOut(BaseModel):
    id: int
    struct_id: int
    factor_id: int
    scope: int
    period_start: date
    period_end: date
    consumption_value: float
    consumption_unit: str
    emission_value: float
    calculation_remark: str

    model_config = {"from_attributes": True}


class CarbonAggregateOut(BaseModel):
    id: int
    struct_id: int
    scope: int
    period_type: str
    period_date: date
    total_emission: float
    emission_intensity: float
    area_sqm: float

    model_config = {"from_attributes": True}


class CarbonIntensityOut(BaseModel):
    struct_id: int
    struct_name: str
    scope: int
    total_emission: float
    area_sqm: float
    emission_intensity: float


class FactorVersionInfo(BaseModel):
    factor_code: str
    current_version: str
    valid_from: date
    valid_to: date | None
    is_active: bool
