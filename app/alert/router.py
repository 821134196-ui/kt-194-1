from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.alert.schemas import (
    AlertRecordQuery,
    AlertRuleCreate,
    AlertRuleOut,
    AlertRuleUpdate,
    ControlCommandCreate,
    ControlCommandOut,
    EnergySavingRuleCreate,
    EnergySavingRuleOut,
)
from app.alert.service import (
    AlertRuleService,
    AlertService,
    ControlService,
    EnergySavingService,
)
from app.common.response import ok
from app.database import get_db

router = APIRouter()

alert_rule_service = AlertRuleService()
alert_service = AlertService()
energy_saving_service = EnergySavingService()
control_service = ControlService()


@router.post("/rule")
async def create_rule(data: AlertRuleCreate, session: AsyncSession = Depends(get_db)):
    rule = await alert_rule_service.create_rule(session, data)
    return ok(AlertRuleOut.model_validate(rule).model_dump())


@router.put("/rule/{rule_id}")
async def update_rule(rule_id: int, data: AlertRuleUpdate, session: AsyncSession = Depends(get_db)):
    rule = await alert_rule_service.update_rule(session, rule_id, data)
    return ok(AlertRuleOut.model_validate(rule).model_dump())


@router.get("/rule")
async def list_rules(
    rule_type: str | None = None,
    is_active: bool | None = None,
    session: AsyncSession = Depends(get_db),
):
    rules = await alert_rule_service.list_rules(session, rule_type, is_active)
    return ok([AlertRuleOut.model_validate(r).model_dump() for r in rules])


@router.get("/alert")
async def list_alerts(
    start: str = Query(...),
    end: str = Query(...),
    rule_id: int | None = None,
    meter_id: int | None = None,
    status: str | None = None,
    severity: str | None = None,
    session: AsyncSession = Depends(get_db),
):
    from datetime import datetime

    query = AlertRecordQuery(
        start=datetime.fromisoformat(start),
        end=datetime.fromisoformat(end),
        rule_id=rule_id,
        meter_id=meter_id,
        status=status,
        severity=severity,
    )
    records = await alert_service.list_alerts(session, query)
    from app.alert.schemas import AlertRecordOut

    return ok([AlertRecordOut.model_validate(r).model_dump() for r in records])


@router.post("/alert/{alert_id}/acknowledge")
async def acknowledge_alert(alert_id: int, session: AsyncSession = Depends(get_db)):
    record = await alert_service.acknowledge_alert(session, alert_id)
    from app.alert.schemas import AlertRecordOut

    return ok(AlertRecordOut.model_validate(record).model_dump())


@router.post("/alert/{alert_id}/resolve")
async def resolve_alert(alert_id: int, session: AsyncSession = Depends(get_db)):
    record = await alert_service.resolve_alert(session, alert_id)
    from app.alert.schemas import AlertRecordOut

    return ok(AlertRecordOut.model_validate(record).model_dump())


@router.post("/saving-rule")
async def create_saving_rule(data: EnergySavingRuleCreate, session: AsyncSession = Depends(get_db)):
    rule = await energy_saving_service.create_rule(session, data)
    return ok(EnergySavingRuleOut.model_validate(rule).model_dump())


@router.get("/saving-rule")
async def list_saving_rules(is_active: bool | None = None, session: AsyncSession = Depends(get_db)):
    rules = await energy_saving_service.list_rules(session, is_active)
    return ok([EnergySavingRuleOut.model_validate(r).model_dump() for r in rules])


@router.get("/suggestion/{struct_id}")
async def get_suggestions(struct_id: int, session: AsyncSession = Depends(get_db)):
    rules = await energy_saving_service.generate_suggestions(session, struct_id)
    return ok([EnergySavingRuleOut.model_validate(r).model_dump() for r in rules])


@router.post("/control")
async def send_control_command(data: ControlCommandCreate, session: AsyncSession = Depends(get_db)):
    command = await control_service.send_command(session, data)
    return ok(ControlCommandOut.model_validate(command).model_dump())


@router.get("/control/{command_id}")
async def check_command_status(command_id: int, session: AsyncSession = Depends(get_db)):
    command = await control_service.check_command_status(session, command_id)
    return ok(ControlCommandOut.model_validate(command).model_dump())
