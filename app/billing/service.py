import json
from datetime import date, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.billing.models import Bill, DisputeTicket, SplitRule, Tenant
from app.billing.schemas import (
    BillGenerationRequest,
    DisputeCreate,
    SplitRuleCreate,
    SplitRuleUpdate,
    TenantCreate,
    TenantUpdate,
)
from app.common.errors import ErrorCode
from app.common.exceptions import DuplicateError, InvalidParamError, NotFoundError
from app.energy.models import EnergyAggregate


class TenantService:
    @staticmethod
    async def create_tenant(session: AsyncSession, data: TenantCreate) -> Tenant:
        result = await session.execute(select(Tenant).where(Tenant.tenant_code == data.tenant_code))
        if result.scalar_one_or_none():
            raise DuplicateError(ErrorCode.BILLING_TENANT_NOT_FOUND, detail="租户编码已存在")
        tenant = Tenant(
            tenant_code=data.tenant_code,
            tenant_name=data.tenant_name,
            struct_id=data.struct_id,
            area_sqm=data.area_sqm,
            contact_person=data.contact_person,
            contact_phone=data.contact_phone,
        )
        session.add(tenant)
        await session.flush()
        return tenant

    @staticmethod
    async def get_tenant(session: AsyncSession, tenant_id: int) -> Tenant:
        result = await session.execute(select(Tenant).where(Tenant.id == tenant_id))
        tenant = result.scalar_one_or_none()
        if not tenant:
            raise NotFoundError(ErrorCode.BILLING_TENANT_NOT_FOUND)
        return tenant

    @staticmethod
    async def list_tenants(session: AsyncSession, struct_id: int | None = None, status: str | None = None) -> list[Tenant]:
        stmt = select(Tenant)
        if struct_id is not None:
            stmt = stmt.where(Tenant.struct_id == struct_id)
        if status is not None:
            stmt = stmt.where(Tenant.status == status)
        result = await session.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def update_tenant(session: AsyncSession, tenant_id: int, data: TenantUpdate) -> Tenant:
        tenant = await TenantService.get_tenant(session, tenant_id)
        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(tenant, field, value)
        await session.flush()
        return tenant


class SplitRuleService:
    @staticmethod
    async def create_rule(session: AsyncSession, data: SplitRuleCreate) -> SplitRule:
        result = await session.execute(select(SplitRule).where(SplitRule.rule_code == data.rule_code))
        if result.scalar_one_or_none():
            raise DuplicateError(ErrorCode.COMMON_DUPLICATE, detail="分摊规则编码已存在")
        rule = SplitRule(
            rule_code=data.rule_code,
            name=data.name,
            split_strategy=data.split_strategy,
            campus_id=data.campus_id,
            meter_type=data.meter_type,
            ratio_config=data.ratio_config,
            period_type=data.period_type,
            is_active=1 if data.is_active else 0,
        )
        session.add(rule)
        await session.flush()
        return rule

    @staticmethod
    async def get_rule(session: AsyncSession, rule_id: int) -> SplitRule:
        result = await session.execute(select(SplitRule).where(SplitRule.id == rule_id))
        rule = result.scalar_one_or_none()
        if not rule:
            raise NotFoundError(ErrorCode.BILLING_SPLIT_STRATEGY_INVALID)
        return rule

    @staticmethod
    async def list_rules(session: AsyncSession, campus_id: int | None = None, meter_type: str | None = None) -> list[SplitRule]:
        stmt = select(SplitRule)
        if campus_id is not None:
            stmt = stmt.where(SplitRule.campus_id == campus_id)
        if meter_type is not None:
            stmt = stmt.where(SplitRule.meter_type == meter_type)
        result = await session.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def update_rule(session: AsyncSession, rule_id: int, data: SplitRuleUpdate) -> SplitRule:
        rule = await SplitRuleService.get_rule(session, rule_id)
        update_data = data.model_dump(exclude_unset=True)
        if "is_active" in update_data:
            update_data["is_active"] = 1 if update_data["is_active"] else 0
        for field, value in update_data.items():
            setattr(rule, field, value)
        await session.flush()
        return rule


class BillingService:
    @staticmethod
    async def generate_bills(session: AsyncSession, req: BillGenerationRequest) -> list[Bill]:
        rule = await SplitRuleService.get_rule(session, req.split_rule_id)

        stmt = select(Tenant).where(
            Tenant.status == "active",
        )
        result = await session.execute(stmt)
        all_tenants = list(result.scalars().all())

        campus_tenants = [t for t in all_tenants if t.struct_id is not None]

        period_start_dt = datetime.combine(req.period_start, datetime.min.time())
        period_end_dt = datetime.combine(req.period_end, datetime.min.time())

        agg_stmt = select(func.sum(EnergyAggregate.value)).where(
            EnergyAggregate.meter_type == rule.meter_type,
            EnergyAggregate.period_start >= period_start_dt,
            EnergyAggregate.period_end <= period_end_dt,
        )
        agg_result = await session.execute(agg_stmt)
        total_consumption = agg_result.scalar() or 0.0

        unit_result = await session.execute(
            select(EnergyAggregate.unit).where(
                EnergyAggregate.meter_type == rule.meter_type,
                EnergyAggregate.period_start >= period_start_dt,
                EnergyAggregate.period_end <= period_end_dt,
            ).limit(1)
        )
        unit = unit_result.scalar_one_or_none() or "kWh"

        bills: list[Bill] = []

        if rule.split_strategy == "by_area":
            total_area = sum(t.area_sqm for t in campus_tenants)
            for tenant in campus_tenants:
                split_ratio = tenant.area_sqm / total_area if total_area > 0 else 0.0
                split_consumption = total_consumption * split_ratio
                detail = json.dumps({
                    "strategy": "by_area",
                    "total_consumption": total_consumption,
                    "tenant_area": tenant.area_sqm,
                    "total_area": total_area,
                    "split_ratio": round(split_ratio, 6),
                    "formula": f"split_ratio = {tenant.area_sqm} / {total_area} = {round(split_ratio, 6)}; split_consumption = {total_consumption} * {round(split_ratio, 6)} = {round(split_consumption, 4)}",
                }, ensure_ascii=False)
                bill = Bill(
                    tenant_id=tenant.id,
                    split_rule_id=rule.id,
                    meter_type=rule.meter_type,
                    period_start=period_start_dt,
                    period_end=period_end_dt,
                    total_consumption=total_consumption,
                    split_ratio=round(split_ratio, 6),
                    split_consumption=round(split_consumption, 4),
                    unit=unit,
                    calculation_detail=detail,
                )
                session.add(bill)
                bills.append(bill)

        elif rule.split_strategy == "by_usage":
            struct_ids = [t.struct_id for t in campus_tenants]
            struct_agg_stmt = select(
                EnergyAggregate.struct_id,
                func.sum(EnergyAggregate.value).label("consumption"),
            ).where(
                EnergyAggregate.meter_type == rule.meter_type,
                EnergyAggregate.period_start >= period_start_dt,
                EnergyAggregate.period_end <= period_end_dt,
                EnergyAggregate.struct_id.in_(struct_ids),
            ).group_by(EnergyAggregate.struct_id)
            struct_agg_result = await session.execute(struct_agg_stmt)
            struct_consumption_map = {row.struct_id: row.consumption for row in struct_agg_result.all()}
            total_tenant_consumption = sum(struct_consumption_map.values())

            for tenant in campus_tenants:
                tenant_consumption = struct_consumption_map.get(tenant.struct_id, 0.0)
                split_ratio = tenant_consumption / total_tenant_consumption if total_tenant_consumption > 0 else 0.0
                split_consumption = total_consumption * split_ratio
                detail = json.dumps({
                    "strategy": "by_usage",
                    "total_consumption": total_consumption,
                    "tenant_consumption": tenant_consumption,
                    "total_tenant_consumption": total_tenant_consumption,
                    "split_ratio": round(split_ratio, 6),
                    "formula": f"split_ratio = {tenant_consumption} / {total_tenant_consumption} = {round(split_ratio, 6)}; split_consumption = {total_consumption} * {round(split_ratio, 6)} = {round(split_consumption, 4)}",
                }, ensure_ascii=False)
                bill = Bill(
                    tenant_id=tenant.id,
                    split_rule_id=rule.id,
                    meter_type=rule.meter_type,
                    period_start=period_start_dt,
                    period_end=period_end_dt,
                    total_consumption=total_consumption,
                    split_ratio=round(split_ratio, 6),
                    split_consumption=round(split_consumption, 4),
                    unit=unit,
                    calculation_detail=detail,
                )
                session.add(bill)
                bills.append(bill)

        elif rule.split_strategy == "by_ratio":
            ratio_config = json.loads(rule.ratio_config) if rule.ratio_config else {}
            total_ratio = sum(float(v) for v in ratio_config.values())
            for tenant in campus_tenants:
                tenant_ratio = float(ratio_config.get(str(tenant.id), 0.0))
                split_ratio = tenant_ratio / total_ratio if total_ratio > 0 else 0.0
                split_consumption = total_consumption * split_ratio
                detail = json.dumps({
                    "strategy": "by_ratio",
                    "total_consumption": total_consumption,
                    "tenant_ratio": tenant_ratio,
                    "total_ratio": total_ratio,
                    "split_ratio": round(split_ratio, 6),
                    "formula": f"split_ratio = {tenant_ratio} / {total_ratio} = {round(split_ratio, 6)}; split_consumption = {total_consumption} * {round(split_ratio, 6)} = {round(split_consumption, 4)}",
                }, ensure_ascii=False)
                bill = Bill(
                    tenant_id=tenant.id,
                    split_rule_id=rule.id,
                    meter_type=rule.meter_type,
                    period_start=period_start_dt,
                    period_end=period_end_dt,
                    total_consumption=total_consumption,
                    split_ratio=round(split_ratio, 6),
                    split_consumption=round(split_consumption, 4),
                    unit=unit,
                    calculation_detail=detail,
                )
                session.add(bill)
                bills.append(bill)

        else:
            raise InvalidParamError(ErrorCode.BILLING_SPLIT_STRATEGY_INVALID)

        await session.flush()
        return bills

    @staticmethod
    async def list_bills(
        session: AsyncSession,
        tenant_id: int | None = None,
        status: str | None = None,
        start: date | None = None,
        end: date | None = None,
    ) -> list[Bill]:
        stmt = select(Bill)
        if tenant_id is not None:
            stmt = stmt.where(Bill.tenant_id == tenant_id)
        if status is not None:
            stmt = stmt.where(Bill.status == status)
        if start is not None:
            stmt = stmt.where(Bill.period_start >= start)
        if end is not None:
            stmt = stmt.where(Bill.period_end <= end)
        result = await session.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def issue_bill(session: AsyncSession, bill_id: int) -> Bill:
        result = await session.execute(select(Bill).where(Bill.id == bill_id))
        bill = result.scalar_one_or_none()
        if not bill:
            raise NotFoundError(ErrorCode.BILLING_TENANT_NOT_FOUND, detail="账单不存在")
        bill.status = "issued"
        bill.issued_at = datetime.utcnow()
        await session.flush()
        return bill


class DisputeService:
    @staticmethod
    async def create_dispute(session: AsyncSession, data: DisputeCreate) -> DisputeTicket:
        result = await session.execute(select(Bill).where(Bill.id == data.bill_id))
        bill = result.scalar_one_or_none()
        if not bill:
            raise NotFoundError(ErrorCode.BILLING_TENANT_NOT_FOUND, detail="账单不存在")
        if bill.status != "issued":
            raise InvalidParamError(ErrorCode.BILLING_ALREADY_SETTLED, detail="仅已发布账单可创建争议")

        ticket = DisputeTicket(
            bill_id=data.bill_id,
            tenant_id=bill.tenant_id,
            reason=data.reason,
        )
        session.add(ticket)

        bill.status = "disputed"
        await session.flush()
        return ticket

    @staticmethod
    async def list_disputes(session: AsyncSession, bill_id: int | None = None, status: str | None = None) -> list[DisputeTicket]:
        stmt = select(DisputeTicket)
        if bill_id is not None:
            stmt = stmt.where(DisputeTicket.bill_id == bill_id)
        if status is not None:
            stmt = stmt.where(DisputeTicket.status == status)
        result = await session.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def resolve_dispute(session: AsyncSession, dispute_id: int, resolution: str, resolved_by: str) -> DisputeTicket:
        result = await session.execute(select(DisputeTicket).where(DisputeTicket.id == dispute_id))
        ticket = result.scalar_one_or_none()
        if not ticket:
            raise NotFoundError(ErrorCode.BILLING_DISPUTE_EXISTS, detail="争议工单不存在")
        ticket.status = "resolved"
        ticket.resolution = resolution
        ticket.resolved_by = resolved_by
        ticket.resolved_at = datetime.utcnow()
        await session.flush()
        return ticket
