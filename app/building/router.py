from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.building.schemas import (
    BuildingStructCreate,
    BuildingStructOut,
    CampusCreate,
    CampusOut,
    CampusUpdate,
    DeviceCreate,
    DeviceOut,
    DeviceUpdate,
    MeterCalibrationCreate,
    MeterCalibrationOut,
    MeterPointCreate,
    MeterPointOut,
    MeterPointUpdate,
)
from app.building.service import (
    BuildingStructService,
    CampusService,
    DeviceService,
    MeterCalibrationService,
    MeterPointService,
)
from app.common.pagination import PaginationParams
from app.common.response import ok, paged
from app.database import get_db

router = APIRouter()


@router.post("/campus", response_model=None)
async def create_campus(data: CampusCreate, db: AsyncSession = Depends(get_db)):
    campus = await CampusService.create_campus(db, data.model_dump())
    return ok(CampusOut.model_validate(campus).model_dump())


@router.get("/campus", response_model=None)
async def list_campuses(pagination: PaginationParams = Depends(), db: AsyncSession = Depends(get_db)):
    items, total = await CampusService.list_campuses(db, pagination.offset, pagination.limit)
    return paged([CampusOut.model_validate(c).model_dump() for c in items], total, pagination.page, pagination.page_size)


@router.get("/campus/{campus_id}", response_model=None)
async def get_campus(campus_id: int, db: AsyncSession = Depends(get_db)):
    campus = await CampusService.get_campus(db, campus_id)
    return ok(CampusOut.model_validate(campus).model_dump())


@router.put("/campus/{campus_id}", response_model=None)
async def update_campus(campus_id: int, data: CampusUpdate, db: AsyncSession = Depends(get_db)):
    campus = await CampusService.update_campus(db, campus_id, data.model_dump(exclude_unset=True))
    return ok(CampusOut.model_validate(campus).model_dump())


@router.post("/struct", response_model=None)
async def create_struct(data: BuildingStructCreate, db: AsyncSession = Depends(get_db)):
    struct = await BuildingStructService.create_struct(db, data.model_dump())
    return ok(BuildingStructOut.model_validate(struct).model_dump())


@router.get("/struct/tree/{campus_id}", response_model=None)
async def get_struct_tree(campus_id: int, db: AsyncSession = Depends(get_db)):
    tree = await BuildingStructService.get_struct_tree(db, campus_id)
    return ok([BuildingStructOut.model_validate(s).model_dump() for s in tree])


@router.get("/struct/{struct_id}", response_model=None)
async def get_struct(struct_id: int, db: AsyncSession = Depends(get_db)):
    struct = await BuildingStructService.get_struct(db, struct_id)
    return ok(BuildingStructOut.model_validate(struct).model_dump())


@router.put("/struct/{struct_id}", response_model=None)
async def update_struct(struct_id: int, data: BuildingStructCreate, db: AsyncSession = Depends(get_db)):
    struct = await BuildingStructService.update_struct(db, struct_id, data.model_dump(exclude_unset=True))
    return ok(BuildingStructOut.model_validate(struct).model_dump())


@router.post("/device", response_model=None)
async def create_device(data: DeviceCreate, db: AsyncSession = Depends(get_db)):
    device = await DeviceService.create_device(db, data.model_dump())
    return ok(DeviceOut.model_validate(device).model_dump())


@router.get("/device", response_model=None)
async def list_devices(
    struct_id: int | None = Query(None),
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
):
    items, total = await DeviceService.list_devices(db, pagination.offset, pagination.limit, struct_id)
    return paged([DeviceOut.model_validate(d).model_dump() for d in items], total, pagination.page, pagination.page_size)


@router.get("/device/{device_id}", response_model=None)
async def get_device(device_id: int, db: AsyncSession = Depends(get_db)):
    device = await DeviceService.get_device(db, device_id)
    return ok(DeviceOut.model_validate(device).model_dump())


@router.put("/device/{device_id}", response_model=None)
async def update_device(device_id: int, data: DeviceUpdate, db: AsyncSession = Depends(get_db)):
    device = await DeviceService.update_device(db, device_id, data.model_dump(exclude_unset=True))
    return ok(DeviceOut.model_validate(device).model_dump())


@router.post("/meter", response_model=None)
async def create_meter_point(data: MeterPointCreate, db: AsyncSession = Depends(get_db)):
    meter = await MeterPointService.create_meter_point(db, data.model_dump())
    return ok(MeterPointOut.model_validate(meter).model_dump())


@router.get("/meter", response_model=None)
async def list_meters(
    struct_id: int = Query(...),
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
):
    items, total = await MeterPointService.list_meters_by_struct(db, struct_id, pagination.offset, pagination.limit)
    return paged([MeterPointOut.model_validate(m).model_dump() for m in items], total, pagination.page, pagination.page_size)


@router.get("/meter/{meter_id}", response_model=None)
async def get_meter_point(meter_id: int, db: AsyncSession = Depends(get_db)):
    meter = await MeterPointService.get_meter_point(db, meter_id)
    return ok(MeterPointOut.model_validate(meter).model_dump())


@router.put("/meter/{meter_id}", response_model=None)
async def update_meter_point(meter_id: int, data: MeterPointUpdate, db: AsyncSession = Depends(get_db)):
    meter = await MeterPointService.get_meter_point(db, meter_id)
    for key, value in data.model_dump(exclude_unset=True).items():
        if key == "is_virtual":
            setattr(meter, key, 1 if value else 0)
        else:
            setattr(meter, key, value)
    await db.flush()
    return ok(MeterPointOut.model_validate(meter).model_dump())


@router.post("/meter/{meter_id}/bind", response_model=None)
async def bind_device(meter_id: int, device_id: int = Query(...), db: AsyncSession = Depends(get_db)):
    meter = await MeterPointService.bind_device(db, meter_id, device_id)
    return ok(MeterPointOut.model_validate(meter).model_dump())


@router.post("/meter/{meter_id}/unbind", response_model=None)
async def unbind_device(meter_id: int, db: AsyncSession = Depends(get_db)):
    meter = await MeterPointService.unbind_device(db, meter_id)
    return ok(MeterPointOut.model_validate(meter).model_dump())


@router.post("/meter/{meter_id}/calibration", response_model=None)
async def create_calibration(meter_id: int, data: MeterCalibrationCreate, db: AsyncSession = Depends(get_db)):
    dump = data.model_dump()
    dump["meter_id"] = meter_id
    calibration = await MeterCalibrationService.create_calibration(db, dump)
    return ok(MeterCalibrationOut.model_validate(calibration).model_dump())


@router.get("/meter/{meter_id}/calibration", response_model=None)
async def list_calibrations(
    meter_id: int,
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
):
    items, total = await MeterCalibrationService.list_calibrations(db, meter_id, pagination.offset, pagination.limit)
    return paged([MeterCalibrationOut.model_validate(c).model_dump() for c in items], total, pagination.page, pagination.page_size)
