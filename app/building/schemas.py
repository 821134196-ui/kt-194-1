from datetime import datetime
from enum import Enum

from pydantic import BaseModel


class CampusStatus(str, Enum):
    active = "active"
    inactive = "inactive"


class StructLevel(str, Enum):
    campus = "campus"
    building = "building"
    floor = "floor"
    zone = "zone"


class DeviceType(str, Enum):
    meter_hvac = "meter_hvac"
    meter_light = "meter_light"
    meter_power = "meter_power"
    meter_water = "meter_water"
    meter_gas = "meter_gas"
    meter_heat = "meter_heat"
    controller_hvac = "controller_hvac"
    controller_light = "controller_light"
    other = "other"


class DeviceStatus(str, Enum):
    active = "active"
    inactive = "inactive"
    decommissioned = "decommissioned"


class MeterType(str, Enum):
    electric = "electric"
    water = "water"
    gas = "gas"
    heat = "heat"


class EnergyCategory(str, Enum):
    hvac = "hvac"
    lighting = "lighting"
    power = "power"
    other = "other"


class MeasurementType(str, Enum):
    cumulative = "cumulative"
    instantaneous = "instantaneous"


class MeterPointStatus(str, Enum):
    active = "active"
    inactive = "inactive"


class CampusCreate(BaseModel):
    code: str
    name: str
    address: str | None = None
    area_sqm: float | None = None
    gps_lat: float | None = None
    gps_lng: float | None = None
    status: CampusStatus = CampusStatus.active


class CampusUpdate(BaseModel):
    name: str | None = None
    address: str | None = None
    area_sqm: float | None = None
    gps_lat: float | None = None
    gps_lng: float | None = None
    status: CampusStatus | None = None


class CampusOut(BaseModel):
    id: int
    code: str
    name: str
    address: str | None
    area_sqm: float | None
    gps_lat: float | None
    gps_lng: float | None
    status: CampusStatus
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class BuildingStructCreate(BaseModel):
    campus_id: int
    parent_id: int | None = None
    level: StructLevel
    name: str
    code: str
    area_sqm: float | None = None
    sort_order: int = 0


class BuildingStructOut(BaseModel):
    id: int
    campus_id: int
    parent_id: int | None
    level: StructLevel
    name: str
    code: str
    area_sqm: float | None
    sort_order: int
    created_at: datetime
    updated_at: datetime
    children: list["BuildingStructOut"] = []

    model_config = {"from_attributes": True}


class DeviceCreate(BaseModel):
    struct_id: int
    device_code: str
    device_name: str
    device_type: DeviceType
    manufacturer: str | None = None
    model: str | None = None
    install_date: datetime | None = None
    warranty_end: datetime | None = None
    status: DeviceStatus = DeviceStatus.active


class DeviceUpdate(BaseModel):
    device_name: str | None = None
    device_type: DeviceType | None = None
    manufacturer: str | None = None
    model: str | None = None
    install_date: datetime | None = None
    warranty_end: datetime | None = None
    status: DeviceStatus | None = None


class DeviceOut(BaseModel):
    id: int
    struct_id: int
    device_code: str
    device_name: str
    device_type: DeviceType
    manufacturer: str | None
    model: str | None
    install_date: datetime | None
    warranty_end: datetime | None
    status: DeviceStatus
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MeterPointCreate(BaseModel):
    struct_id: int
    device_id: int | None = None
    meter_code: str
    meter_type: MeterType
    energy_category: EnergyCategory
    measurement_type: MeasurementType
    unit: str
    transform_ratio: float = 1.0
    is_virtual: bool = False
    parent_meter_id: int | None = None


class MeterPointUpdate(BaseModel):
    meter_code: str | None = None
    meter_type: MeterType | None = None
    energy_category: EnergyCategory | None = None
    measurement_type: MeasurementType | None = None
    unit: str | None = None
    transform_ratio: float | None = None
    is_virtual: bool | None = None
    parent_meter_id: int | None = None
    status: MeterPointStatus | None = None


class MeterPointOut(BaseModel):
    id: int
    struct_id: int
    device_id: int | None
    meter_code: str
    meter_type: MeterType
    energy_category: EnergyCategory
    measurement_type: MeasurementType
    unit: str
    transform_ratio: float
    is_virtual: bool
    parent_meter_id: int | None
    status: MeterPointStatus
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MeterCalibrationCreate(BaseModel):
    meter_id: int
    calibrated_at: datetime
    calibrator: str
    before_value: float
    after_value: float
    adjustment: float
    valid_from: datetime
    valid_to: datetime
    remark: str | None = None


class MeterCalibrationOut(BaseModel):
    id: int
    meter_id: int
    calibrated_at: datetime
    calibrator: str
    before_value: float
    after_value: float
    adjustment: float
    valid_from: datetime
    valid_to: datetime
    remark: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
