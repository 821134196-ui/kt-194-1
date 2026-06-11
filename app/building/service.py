from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.building.models import BuildingStruct, Campus, Device, MeterCalibration, MeterPoint
from app.common.errors import ErrorCode
from app.common.exceptions import DuplicateError, NotFoundError
from app.database import async_session_factory


class CampusService:
    @staticmethod
    async def create_campus(session: AsyncSession, data: dict) -> Campus:
        stmt = select(Campus).where(Campus.code == data["code"])
        result = await session.execute(stmt)
        if result.scalar_one_or_none():
            raise DuplicateError(ErrorCode.BUILDING_CAMPUS_DUPLICATE)
        campus = Campus(**data)
        session.add(campus)
        await session.flush()
        return campus

    @staticmethod
    async def get_campus(session: AsyncSession, campus_id: int) -> Campus:
        stmt = select(Campus).where(Campus.id == campus_id)
        result = await session.execute(stmt)
        campus = result.scalar_one_or_none()
        if not campus:
            raise NotFoundError(ErrorCode.BUILDING_CAMPUS_NOT_FOUND)
        return campus

    @staticmethod
    async def list_campuses(session: AsyncSession, offset: int, limit: int) -> tuple[list[Campus], int]:
        count_stmt = select(func.count()).select_from(Campus)
        total = (await session.execute(count_stmt)).scalar_one()
        stmt = select(Campus).offset(offset).limit(limit).order_by(Campus.id.desc())
        result = await session.execute(stmt)
        return list(result.scalars().all()), total

    @staticmethod
    async def update_campus(session: AsyncSession, campus_id: int, data: dict) -> Campus:
        campus = await CampusService.get_campus(session, campus_id)
        for key, value in data.items():
            if value is not None:
                setattr(campus, key, value)
        await session.flush()
        return campus


class BuildingStructService:
    @staticmethod
    async def create_struct(session: AsyncSession, data: dict) -> BuildingStruct:
        stmt = select(Campus).where(Campus.id == data["campus_id"])
        result = await session.execute(stmt)
        if not result.scalar_one_or_none():
            raise NotFoundError(ErrorCode.BUILDING_CAMPUS_NOT_FOUND)
        struct = BuildingStruct(**data)
        session.add(struct)
        await session.flush()
        return struct

    @staticmethod
    async def get_struct_tree(session: AsyncSession, campus_id: int) -> list[BuildingStruct]:
        stmt = select(BuildingStruct).where(BuildingStruct.campus_id == campus_id)
        result = await session.execute(stmt)
        all_nodes = list(result.scalars().all())

        node_map = {node.id: node for node in all_nodes}
        for node in all_nodes:
            node.children = []

        roots = []
        for node in all_nodes:
            if node.parent_id is None:
                roots.append(node)
            else:
                parent = node_map.get(node.parent_id)
                if parent:
                    parent.children.append(node)

        roots.sort(key=lambda x: x.sort_order)
        for node in all_nodes:
            node.children.sort(key=lambda x: x.sort_order)

        return roots

    @staticmethod
    async def get_struct(session: AsyncSession, struct_id: int) -> BuildingStruct:
        stmt = select(BuildingStruct).where(BuildingStruct.id == struct_id)
        result = await session.execute(stmt)
        struct = result.scalar_one_or_none()
        if not struct:
            raise NotFoundError(ErrorCode.BUILDING_STRUCT_NOT_FOUND)
        return struct

    @staticmethod
    async def update_struct(session: AsyncSession, struct_id: int, data: dict) -> BuildingStruct:
        struct = await BuildingStructService.get_struct(session, struct_id)
        for key, value in data.items():
            if value is not None:
                setattr(struct, key, value)
        await session.flush()
        return struct


class DeviceService:
    @staticmethod
    async def create_device(session: AsyncSession, data: dict) -> Device:
        stmt = select(BuildingStruct).where(BuildingStruct.id == data["struct_id"])
        result = await session.execute(stmt)
        if not result.scalar_one_or_none():
            raise NotFoundError(ErrorCode.BUILDING_STRUCT_NOT_FOUND)
        device = Device(**data)
        session.add(device)
        await session.flush()
        return device

    @staticmethod
    async def get_device(session: AsyncSession, device_id: int) -> Device:
        stmt = select(Device).where(Device.id == device_id)
        result = await session.execute(stmt)
        device = result.scalar_one_or_none()
        if not device:
            raise NotFoundError(ErrorCode.BUILDING_DEVICE_NOT_FOUND)
        return device

    @staticmethod
    async def list_devices(session: AsyncSession, offset: int, limit: int, struct_id: int | None = None) -> tuple[list[Device], int]:
        count_stmt = select(func.count()).select_from(Device)
        list_stmt = select(Device)
        if struct_id is not None:
            count_stmt = count_stmt.where(Device.struct_id == struct_id)
            list_stmt = list_stmt.where(Device.struct_id == struct_id)
        total = (await session.execute(count_stmt)).scalar_one()
        list_stmt = list_stmt.offset(offset).limit(limit).order_by(Device.id.desc())
        result = await session.execute(list_stmt)
        return list(result.scalars().all()), total

    @staticmethod
    async def update_device(session: AsyncSession, device_id: int, data: dict) -> Device:
        device = await DeviceService.get_device(session, device_id)
        for key, value in data.items():
            if value is not None:
                setattr(device, key, value)
        await session.flush()
        return device


class MeterPointService:
    @staticmethod
    async def create_meter_point(session: AsyncSession, data: dict) -> MeterPoint:
        stmt = select(BuildingStruct).where(BuildingStruct.id == data["struct_id"])
        result = await session.execute(stmt)
        if not result.scalar_one_or_none():
            raise NotFoundError(ErrorCode.BUILDING_STRUCT_NOT_FOUND)
        if data.get("device_id"):
            stmt = select(Device).where(Device.id == data["device_id"])
            result = await session.execute(stmt)
            if not result.scalar_one_or_none():
                raise NotFoundError(ErrorCode.BUILDING_DEVICE_NOT_FOUND)
        db_data = {**data, "is_virtual": 1 if data.get("is_virtual") else 0}
        meter = MeterPoint(**db_data)
        session.add(meter)
        await session.flush()
        return meter

    @staticmethod
    async def get_meter_point(session: AsyncSession, meter_id: int) -> MeterPoint:
        stmt = select(MeterPoint).where(MeterPoint.id == meter_id)
        result = await session.execute(stmt)
        meter = result.scalar_one_or_none()
        if not meter:
            raise NotFoundError(ErrorCode.BUILDING_METER_NOT_FOUND)
        return meter

    @staticmethod
    async def list_meters_by_struct(session: AsyncSession, struct_id: int, offset: int, limit: int) -> tuple[list[MeterPoint], int]:
        count_stmt = select(func.count()).select_from(MeterPoint).where(MeterPoint.struct_id == struct_id)
        total = (await session.execute(count_stmt)).scalar_one()
        list_stmt = select(MeterPoint).where(MeterPoint.struct_id == struct_id).offset(offset).limit(limit).order_by(MeterPoint.id.desc())
        result = await session.execute(list_stmt)
        return list(result.scalars().all()), total

    @staticmethod
    async def bind_device(session: AsyncSession, meter_id: int, device_id: int) -> MeterPoint:
        meter = await MeterPointService.get_meter_point(session, meter_id)
        stmt = select(Device).where(Device.id == device_id)
        result = await session.execute(stmt)
        if not result.scalar_one_or_none():
            raise NotFoundError(ErrorCode.BUILDING_DEVICE_NOT_FOUND)
        meter.device_id = device_id
        await session.flush()
        return meter

    @staticmethod
    async def unbind_device(session: AsyncSession, meter_id: int) -> MeterPoint:
        meter = await MeterPointService.get_meter_point(session, meter_id)
        if meter.device_id is None:
            raise NotFoundError(ErrorCode.BUILDING_METER_UNBOUND)
        meter.device_id = None
        await session.flush()
        return meter


class MeterCalibrationService:
    @staticmethod
    async def create_calibration(session: AsyncSession, data: dict) -> MeterCalibration:
        stmt = select(MeterPoint).where(MeterPoint.id == data["meter_id"])
        result = await session.execute(stmt)
        if not result.scalar_one_or_none():
            raise NotFoundError(ErrorCode.BUILDING_METER_NOT_FOUND)
        calibration = MeterCalibration(**data)
        session.add(calibration)
        await session.flush()
        return calibration

    @staticmethod
    async def list_calibrations(session: AsyncSession, meter_id: int, offset: int, limit: int) -> tuple[list[MeterCalibration], int]:
        count_stmt = select(func.count()).select_from(MeterCalibration).where(MeterCalibration.meter_id == meter_id)
        total = (await session.execute(count_stmt)).scalar_one()
        list_stmt = select(MeterCalibration).where(MeterCalibration.meter_id == meter_id).offset(offset).limit(limit).order_by(MeterCalibration.id.desc())
        result = await session.execute(list_stmt)
        return list(result.scalars().all()), total
