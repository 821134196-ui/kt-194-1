from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.response import ok
from app.database import get_db
from app.report.schemas import (
    BmsDataQuery,
    BmsIntegrationCreate,
    BmsIntegrationOut,
    EsgMetric,
    RegulatoryReportRequest,
    ReportTaskCreate,
    ReportTaskOut,
    ReportTemplateCreate,
    ReportTemplateOut,
)
from app.report.service import BmsService, ReportService, ReportTemplateService

router = APIRouter()


@router.post("/template")
async def create_template(data: ReportTemplateCreate, session: AsyncSession = Depends(get_db)):
    obj = await ReportTemplateService.create_template(session, data)
    return ok(ReportTemplateOut.model_validate(obj).model_dump())


@router.get("/template")
async def list_templates(
    report_type: Optional[str] = Query(None),
    session: AsyncSession = Depends(get_db),
):
    items = await ReportTemplateService.list_templates(session, report_type)
    return ok([ReportTemplateOut.model_validate(i).model_dump() for i in items])


@router.get("/template/{template_id}")
async def get_template(template_id: int, session: AsyncSession = Depends(get_db)):
    obj = await ReportTemplateService.get_template(session, template_id)
    return ok(ReportTemplateOut.model_validate(obj).model_dump())


@router.post("/task")
async def create_task(data: ReportTaskCreate, session: AsyncSession = Depends(get_db)):
    obj = await ReportService.create_task(session, data)
    return ok(ReportTaskOut.model_validate(obj).model_dump())


@router.post("/task/{task_id}/generate")
async def generate_report(task_id: int, session: AsyncSession = Depends(get_db)):
    obj = await ReportService.generate_report(session, task_id)
    return ok(ReportTaskOut.model_validate(obj).model_dump())


@router.get("/task")
async def list_tasks(
    template_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    session: AsyncSession = Depends(get_db),
):
    items = await ReportService.list_tasks(session, template_id, status)
    return ok([ReportTaskOut.model_validate(i).model_dump() for i in items])


@router.get("/task/{task_id}")
async def get_task(task_id: int, session: AsyncSession = Depends(get_db)):
    obj = await ReportService.get_task(session, task_id)
    return ok(ReportTaskOut.model_validate(obj).model_dump())


@router.get("/esg/{struct_id}")
async def get_esg_metrics(
    struct_id: int,
    year: int = Query(...),
    session: AsyncSession = Depends(get_db),
):
    metrics = await ReportService.generate_esg_metrics(session, struct_id, year)
    return ok([m.model_dump() for m in metrics])


@router.post("/regulatory")
async def generate_regulatory_report(req: RegulatoryReportRequest, session: AsyncSession = Depends(get_db)):
    obj = await ReportService.generate_regulatory_report(session, req)
    return ok(ReportTaskOut.model_validate(obj).model_dump())


@router.post("/bms")
async def create_bms_integration(data: BmsIntegrationCreate, session: AsyncSession = Depends(get_db)):
    obj = await BmsService.create_integration(session, data)
    return ok(BmsIntegrationOut.model_validate(obj).model_dump())


@router.get("/bms")
async def list_bms_integrations(
    is_active: Optional[bool] = Query(None),
    session: AsyncSession = Depends(get_db),
):
    items = await BmsService.list_integrations(session, is_active)
    return ok([BmsIntegrationOut.model_validate(i).model_dump() for i in items])


@router.post("/bms/{bms_id}/test")
async def test_bms_connection(bms_id: int, session: AsyncSession = Depends(get_db)):
    result = await BmsService.test_connection(session, bms_id)
    return ok({"connected": result})


@router.post("/bms/{bms_id}/sync")
async def sync_bms_data(bms_id: int, body: BmsDataQuery, session: AsyncSession = Depends(get_db)):
    data = await BmsService.sync_data(session, bms_id, body.data_type, body.start, body.end)
    return ok(data)
