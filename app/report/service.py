from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.errors import ErrorCode
from app.common.exceptions import NotFoundError
from app.report.bms_api import BmsClient
from app.report.models import BmsIntegration, ReportTask, ReportTemplate
from app.report.schemas import (
    BmsIntegrationCreate,
    EsgMetric,
    RegulatoryReportRequest,
    ReportTaskCreate,
    ReportTemplateCreate,
)


class ReportTemplateService:
    @staticmethod
    async def create_template(session: AsyncSession, data: ReportTemplateCreate) -> ReportTemplate:
        obj = ReportTemplate(
            template_code=data.template_code,
            name=data.name,
            report_type=data.report_type,
            description=data.description,
            template_config=data.template_config,
        )
        session.add(obj)
        await session.flush()
        return obj

    @staticmethod
    async def list_templates(session: AsyncSession, report_type: str | None = None) -> list[ReportTemplate]:
        stmt = select(ReportTemplate)
        if report_type:
            stmt = stmt.where(ReportTemplate.report_type == report_type)
        result = await session.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def get_template(session: AsyncSession, template_id: int) -> ReportTemplate:
        obj = await session.get(ReportTemplate, template_id)
        if not obj:
            raise NotFoundError(ErrorCode.REPORT_TEMPLATE_NOT_FOUND)
        return obj


class ReportService:
    @staticmethod
    async def create_task(session: AsyncSession, data: ReportTaskCreate) -> ReportTask:
        await ReportTemplateService.get_template(session, data.template_id)
        obj = ReportTask(
            template_id=data.template_id,
            struct_id=data.struct_id,
            period_start=data.period_start,
            period_end=data.period_end,
            format=data.format,
            status="pending",
        )
        session.add(obj)
        await session.flush()
        return obj

    @staticmethod
    async def generate_report(session: AsyncSession, task_id: int) -> ReportTask:
        task = await session.get(ReportTask, task_id)
        if not task:
            raise NotFoundError(ErrorCode.REPORT_TEMPLATE_NOT_FOUND)
        task.status = "processing"
        await session.flush()

        template = await session.get(ReportTemplate, task.template_id)
        template_code = template.template_code if template else "unknown"

        task.file_path = f"/reports/{task_id}_{template_code}.{task.format}"
        task.status = "completed"
        task.completed_at = datetime.utcnow()
        await session.flush()
        return task

    @staticmethod
    async def list_tasks(
        session: AsyncSession,
        template_id: int | None = None,
        status: str | None = None,
    ) -> list[ReportTask]:
        stmt = select(ReportTask)
        if template_id:
            stmt = stmt.where(ReportTask.template_id == template_id)
        if status:
            stmt = stmt.where(ReportTask.status == status)
        result = await session.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def get_task(session: AsyncSession, task_id: int) -> ReportTask:
        obj = await session.get(ReportTask, task_id)
        if not obj:
            raise NotFoundError(ErrorCode.REPORT_TEMPLATE_NOT_FOUND)
        return obj

    @staticmethod
    async def generate_esg_metrics(session: AsyncSession, struct_id: int, year: int) -> list[EsgMetric]:
        period = f"{year}"
        metrics = [
            EsgMetric(
                category="GHG",
                indicator="GHG总排放",
                value=0.0,
                unit="tCO2e",
                period=period,
            ),
            EsgMetric(
                category="Energy",
                indicator="能耗强度",
                value=0.0,
                unit="kWh/m2",
                period=period,
            ),
            EsgMetric(
                category="Energy",
                indicator="可再生能源占比",
                value=0.0,
                unit="%",
                period=period,
            ),
            EsgMetric(
                category="Carbon",
                indicator="碳排放强度",
                value=0.0,
                unit="kgCO2/m2",
                period=period,
            ),
        ]
        return metrics

    @staticmethod
    async def generate_regulatory_report(session: AsyncSession, req: RegulatoryReportRequest) -> ReportTask:
        obj = ReportTask(
            template_id=0,
            struct_id=req.struct_id,
            period_start=req.period_start,
            period_end=req.period_end,
            format="pdf",
            status="pending",
        )
        session.add(obj)
        await session.flush()
        return obj


class BmsService:
    @staticmethod
    async def create_integration(session: AsyncSession, data: BmsIntegrationCreate) -> BmsIntegration:
        obj = BmsIntegration(
            name=data.name,
            bms_type=data.bms_type,
            api_endpoint=data.api_endpoint,
            auth_type=data.auth_type,
            auth_config=data.auth_config,
            sync_interval_minutes=data.sync_interval_minutes,
        )
        session.add(obj)
        await session.flush()
        return obj

    @staticmethod
    async def list_integrations(session: AsyncSession, is_active: bool | None = None) -> list[BmsIntegration]:
        stmt = select(BmsIntegration)
        if is_active is not None:
            stmt = stmt.where(BmsIntegration.is_active == is_active)
        result = await session.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def test_connection(session: AsyncSession, bms_id: int) -> bool:
        integration = await session.get(BmsIntegration, bms_id)
        if not integration:
            raise NotFoundError(ErrorCode.REPORT_BMS_CONNECTION_FAILED)
        client = BmsClient(integration)
        return await client.test_connection()

    @staticmethod
    async def sync_data(
        session: AsyncSession,
        bms_id: int,
        data_type: str,
        start: datetime,
        end: datetime,
    ) -> list[dict]:
        integration = await session.get(BmsIntegration, bms_id)
        if not integration:
            raise NotFoundError(ErrorCode.REPORT_BMS_CONNECTION_FAILED)
        client = BmsClient(integration)
        data = await client.fetch_data(data_type, start, end)
        integration.last_sync_at = datetime.utcnow()
        await session.flush()
        return data
