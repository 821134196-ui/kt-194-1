import datetime
import enum

from sqlalchemy import Column, DateTime, Enum, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.database import Base


class CampusStatus(str, enum.Enum):
    active = "active"
    inactive = "inactive"


class StructLevel(str, enum.Enum):
    campus = "campus"
    building = "building"
    floor = "floor"
    zone = "zone"


class DeviceType(str, enum.Enum):
    meter_hvac = "meter_hvac"
    meter_light = "meter_light"
    meter_power = "meter_power"
    meter_water = "meter_water"
    meter_gas = "meter_gas"
    meter_heat = "meter_heat"
    controller_hvac = "controller_hvac"
    controller_light = "controller_light"
    other = "other"


class DeviceStatus(str, enum.Enum):
    active = "active"
    inactive = "inactive"
    decommissioned = "decommissioned"


class MeterType(str, enum.Enum):
    electric = "electric"
    water = "water"
    gas = "gas"
    heat = "heat"


class EnergyCategory(str, enum.Enum):
    hvac = "hvac"
    lighting = "lighting"
    power = "power"
    other = "other"


class MeasurementType(str, enum.Enum):
    cumulative = "cumulative"
    instantaneous = "instantaneous"


class MeterPointStatus(str, enum.Enum):
    active = "active"
    inactive = "inactive"


class Campus(Base):
    __tablename__ = "campus"

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(64), unique=True, nullable=False)
    name = Column(String(128), nullable=False)
    address = Column(String(256), nullable=True)
    area_sqm = Column(Float, nullable=True)
    gps_lat = Column(Float, nullable=True)
    gps_lng = Column(Float, nullable=True)
    status = Column(Enum(CampusStatus), default=CampusStatus.active, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow, nullable=False)


class BuildingStruct(Base):
    __tablename__ = "building_struct"

    id = Column(Integer, primary_key=True, autoincrement=True)
    campus_id = Column(Integer, ForeignKey("campus.id"), nullable=False)
    parent_id = Column(Integer, ForeignKey("building_struct.id"), nullable=True)
    level = Column(Enum(StructLevel), nullable=False)
    name = Column(String(128), nullable=False)
    code = Column(String(64), nullable=False)
    area_sqm = Column(Float, nullable=True)
    sort_order = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow, nullable=False)

    children = relationship("BuildingStruct", backref="parent", remote_side=[id], lazy="selectin")


class Device(Base):
    __tablename__ = "device"

    id = Column(Integer, primary_key=True, autoincrement=True)
    struct_id = Column(Integer, ForeignKey("building_struct.id"), nullable=False)
    device_code = Column(String(64), unique=True, nullable=False)
    device_name = Column(String(128), nullable=False)
    device_type = Column(Enum(DeviceType), nullable=False)
    manufacturer = Column(String(128), nullable=True)
    model = Column(String(128), nullable=True)
    install_date = Column(DateTime, nullable=True)
    warranty_end = Column(DateTime, nullable=True)
    status = Column(Enum(DeviceStatus), default=DeviceStatus.active, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow, nullable=False)


class MeterPoint(Base):
    __tablename__ = "meter_point"

    id = Column(Integer, primary_key=True, autoincrement=True)
    struct_id = Column(Integer, ForeignKey("building_struct.id"), nullable=False)
    device_id = Column(Integer, ForeignKey("device.id"), nullable=True)
    meter_code = Column(String(64), unique=True, nullable=False)
    meter_type = Column(Enum(MeterType), nullable=False)
    energy_category = Column(Enum(EnergyCategory), nullable=False)
    measurement_type = Column(Enum(MeasurementType), nullable=False)
    unit = Column(String(32), nullable=False)
    transform_ratio = Column(Float, default=1.0, nullable=False)
    is_virtual = Column(Integer, default=0, nullable=False)
    parent_meter_id = Column(Integer, ForeignKey("meter_point.id"), nullable=True)
    status = Column(Enum(MeterPointStatus), default=MeterPointStatus.active, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow, nullable=False)


class MeterCalibration(Base):
    __tablename__ = "meter_calibration"

    id = Column(Integer, primary_key=True, autoincrement=True)
    meter_id = Column(Integer, ForeignKey("meter_point.id"), nullable=False)
    calibrated_at = Column(DateTime, nullable=False)
    calibrator = Column(String(64), nullable=False)
    before_value = Column(Float, nullable=False)
    after_value = Column(Float, nullable=False)
    adjustment = Column(Float, nullable=False)
    valid_from = Column(DateTime, nullable=False)
    valid_to = Column(DateTime, nullable=False)
    remark = Column(String(512), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
