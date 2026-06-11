from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.billing.schemas import (
    BillGenerationRequest,
    BillOut,
    DisputeCreate,
    DisputeOut,
    SplitRuleCreate,
    SplitRuleOut,
    SplitRuleUpdate,
    TenantCreate,
    TenantOut,
    TenantUpdate,
)
from app.billing.service import BillingService, DisputeService, SplitRuleService, TenantService
from app.common.response import ok
from app.database import get_db

router = APIRouter()


@router.post("/tenant")
async def create_tenant(data: TenantCreate, session: AsyncSession = Depends(get_db)):
    tenant = await TenantService.create_tenant(session, data)
    return ok(TenantOut.model_validate(tenant).model_dump())


@router.get("/tenant")
async def list_tenants(
    struct_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    session: AsyncSession = Depends(get_db),
):
    tenants = await TenantService.list_tenants(session, struct_id=struct_id, status=status)
    return ok([TenantOut.model_validate(t).model_dump() for t in tenants])


@router.get("/tenant/{tenant_id}")
async def get_tenant(tenant_id: int, session: AsyncSession = Depends(get_db)):
    tenant = await TenantService.get_tenant(session, tenant_id)
    return ok(TenantOut.model_validate(tenant).model_dump())


@router.put("/tenant/{tenant_id}")
async def update_tenant(tenant_id: int, data: TenantUpdate, session: AsyncSession = Depends(get_db)):
    tenant = await TenantService.update_tenant(session, tenant_id, data)
    return ok(TenantOut.model_validate(tenant).model_dump())


@router.post("/split-rule")
async def create_split_rule(data: SplitRuleCreate, session: AsyncSession = Depends(get_db)):
    rule = await SplitRuleService.create_rule(session, data)
    return ok(SplitRuleOut.model_validate(rule).model_dump())


@router.get("/split-rule")
async def list_split_rules(
    campus_id: Optional[int] = Query(None),
    meter_type: Optional[str] = Query(None),
    session: AsyncSession = Depends(get_db),
):
    rules = await SplitRuleService.list_rules(session, campus_id=campus_id, meter_type=meter_type)
    return ok([SplitRuleOut.model_validate(r).model_dump() for r in rules])


@router.get("/split-rule/{rule_id}")
async def get_split_rule(rule_id: int, session: AsyncSession = Depends(get_db)):
    rule = await SplitRuleService.get_rule(session, rule_id)
    return ok(SplitRuleOut.model_validate(rule).model_dump())


@router.put("/split-rule/{rule_id}")
async def update_split_rule(rule_id: int, data: SplitRuleUpdate, session: AsyncSession = Depends(get_db)):
    rule = await SplitRuleService.update_rule(session, rule_id, data)
    return ok(SplitRuleOut.model_validate(rule).model_dump())


@router.post("/bill/generate")
async def generate_bills(data: BillGenerationRequest, session: AsyncSession = Depends(get_db)):
    bills = await BillingService.generate_bills(session, data)
    return ok([BillOut.model_validate(b).model_dump() for b in bills])


@router.get("/bill")
async def list_bills(
    tenant_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    start: Optional[date] = Query(None),
    end: Optional[date] = Query(None),
    session: AsyncSession = Depends(get_db),
):
    bills = await BillingService.list_bills(session, tenant_id=tenant_id, status=status, start=start, end=end)
    return ok([BillOut.model_validate(b).model_dump() for b in bills])


@router.post("/bill/{bill_id}/issue")
async def issue_bill(bill_id: int, session: AsyncSession = Depends(get_db)):
    bill = await BillingService.issue_bill(session, bill_id)
    return ok(BillOut.model_validate(bill).model_dump())


@router.post("/dispute")
async def create_dispute(data: DisputeCreate, session: AsyncSession = Depends(get_db)):
    ticket = await DisputeService.create_dispute(session, data)
    return ok(DisputeOut.model_validate(ticket).model_dump())


@router.get("/dispute")
async def list_disputes(
    bill_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    session: AsyncSession = Depends(get_db),
):
    tickets = await DisputeService.list_disputes(session, bill_id=bill_id, status=status)
    return ok([DisputeOut.model_validate(t).model_dump() for t in tickets])


@router.post("/dispute/{dispute_id}/resolve")
async def resolve_dispute(dispute_id: int, resolution: str, resolved_by: str, session: AsyncSession = Depends(get_db)):
    ticket = await DisputeService.resolve_dispute(session, dispute_id, resolution=resolution, resolved_by=resolved_by)
    return ok(DisputeOut.model_validate(ticket).model_dump())
