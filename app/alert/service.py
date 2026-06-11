from datetime import datetime, timedelta

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.alert.control_stub import control_stub
from app.alert.models import AlertRecord, AlertRule, ControlCommand, EnergySavingRule
from app.alert.schemas import (
    AlertRecordQuery,
    AlertRuleCreate,
    AlertRuleUpdate,
    ControlCommandCreate,
    EnergySavingRuleCreate,
)
from app.common.errors import ErrorCode
from app.common.exceptions import DuplicateError, NotFoundError


class AlertRuleService:
    async def create_rule(self, session: AsyncSession, data: AlertRuleCreate) -> AlertRule:
        existing = await session.execute(
            select(AlertRule).where(AlertRule.rule_code == data.rule_code)
        )
        if existing.scalar_one_or_none() is not None:
            raise DuplicateError(ErrorCode.ALERT_RULE_DUPLICATE)
        rule = AlertRule(**data.model_dump())
        session.add(rule)
        await session.flush()
        return rule

    async def update_rule(self, session: AsyncSession, rule_id: int, data: AlertRuleUpdate) -> AlertRule:
        rule = await session.get(AlertRule, rule_id)
        if rule is None:
            raise NotFoundError(ErrorCode.ALERT_RULE_NOT_FOUND)
        update_data = data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(rule, key, value)
        await session.flush()
        return rule

    async def list_rules(self, session: AsyncSession, rule_type: str | None = None, is_active: bool | None = None) -> list[AlertRule]:
        stmt = select(AlertRule)
        if rule_type is not None:
            stmt = stmt.where(AlertRule.rule_type == rule_type)
        if is_active is not None:
            stmt = stmt.where(AlertRule.is_active == is_active)
        result = await session.execute(stmt)
        return list(result.scalars().all())

    async def get_rule(self, session: AsyncSession, rule_id: int) -> AlertRule:
        rule = await session.get(AlertRule, rule_id)
        if rule is None:
            raise NotFoundError(ErrorCode.ALERT_RULE_NOT_FOUND)
        return rule


class AlertService:
    async def evaluate_alerts(self, session: AsyncSession, meter_id: int, meter_type: str, value: float) -> list[AlertRecord]:
        stmt = select(AlertRule).where(
            and_(AlertRule.is_active == True, AlertRule.meter_type == meter_type)
        )
        result = await session.execute(stmt)
        rules = list(result.scalars().all())
        triggered = []
        for rule in rules:
            if not self._check_condition(rule.condition, value, rule.threshold_value, rule.threshold_value2):
                continue
            cooldown_stmt = select(AlertRecord).where(
                and_(
                    AlertRecord.rule_id == rule.id,
                    AlertRecord.meter_id == meter_id,
                    AlertRecord.status == "firing",
                    AlertRecord.fired_at >= datetime.utcnow() - timedelta(minutes=rule.cooldown_minutes),
                )
            )
            recent = await session.execute(cooldown_stmt)
            if recent.scalar_one_or_none() is not None:
                continue
            record = AlertRecord(
                rule_id=rule.id,
                meter_id=meter_id,
                struct_id=0,
                alert_value=value,
                threshold_value=rule.threshold_value,
                severity=rule.severity,
                status="firing",
            )
            session.add(record)
            triggered.append(record)
        await session.flush()
        return triggered

    def _check_condition(self, condition: str, value: float, threshold: float, threshold2: float | None) -> bool:
        if condition == "gt":
            return value > threshold
        elif condition == "lt":
            return value < threshold
        elif condition == "eq":
            return value == threshold
        elif condition == "gte":
            return value >= threshold
        elif condition == "lte":
            return value <= threshold
        elif condition == "between":
            if threshold2 is None:
                return False
            return threshold <= value <= threshold2
        return False

    async def list_alerts(self, session: AsyncSession, query: AlertRecordQuery) -> list[AlertRecord]:
        stmt = select(AlertRecord).where(
            and_(
                AlertRecord.fired_at >= query.start,
                AlertRecord.fired_at <= query.end,
            )
        )
        if query.rule_id is not None:
            stmt = stmt.where(AlertRecord.rule_id == query.rule_id)
        if query.meter_id is not None:
            stmt = stmt.where(AlertRecord.meter_id == query.meter_id)
        if query.status is not None:
            stmt = stmt.where(AlertRecord.status == query.status)
        if query.severity is not None:
            stmt = stmt.where(AlertRecord.severity == query.severity)
        result = await session.execute(stmt)
        return list(result.scalars().all())

    async def acknowledge_alert(self, session: AsyncSession, alert_id: int) -> AlertRecord:
        record = await session.get(AlertRecord, alert_id)
        if record is None:
            raise NotFoundError(ErrorCode.ALERT_RULE_NOT_FOUND)
        record.status = "acknowledged"
        record.acknowledged_at = datetime.utcnow()
        await session.flush()
        return record

    async def resolve_alert(self, session: AsyncSession, alert_id: int) -> AlertRecord:
        record = await session.get(AlertRecord, alert_id)
        if record is None:
            raise NotFoundError(ErrorCode.ALERT_RULE_NOT_FOUND)
        record.status = "resolved"
        record.resolved_at = datetime.utcnow()
        await session.flush()
        return record


class EnergySavingService:
    async def create_rule(self, session: AsyncSession, data: EnergySavingRuleCreate) -> EnergySavingRule:
        existing = await session.execute(
            select(EnergySavingRule).where(EnergySavingRule.rule_code == data.rule_code)
        )
        if existing.scalar_one_or_none() is not None:
            raise DuplicateError(ErrorCode.ALERT_RULE_DUPLICATE, detail="节能规则编码已存在")
        rule = EnergySavingRule(**data.model_dump())
        session.add(rule)
        await session.flush()
        return rule

    async def list_rules(self, session: AsyncSession, is_active: bool | None = None) -> list[EnergySavingRule]:
        stmt = select(EnergySavingRule)
        if is_active is not None:
            stmt = stmt.where(EnergySavingRule.is_active == is_active)
        result = await session.execute(stmt)
        return list(result.scalars().all())

    async def generate_suggestions(self, session: AsyncSession, struct_id: int) -> list[EnergySavingRule]:
        stmt = select(EnergySavingRule).where(EnergySavingRule.is_active == True)
        result = await session.execute(stmt)
        return list(result.scalars().all())


class ControlService:
    async def send_command(self, session: AsyncSession, data: ControlCommandCreate) -> ControlCommand:
        result = await control_stub.send_command(data.target_device_id, data.command_type, data.payload)
        command = ControlCommand(
            target_device_id=data.target_device_id,
            command_type=data.command_type,
            payload=data.payload,
            status=result["status"],
            sent_at=datetime.utcnow(),
        )
        session.add(command)
        await session.flush()
        return command

    async def check_command_status(self, session: AsyncSession, command_id: int) -> ControlCommand:
        command = await session.get(ControlCommand, command_id)
        if command is None:
            raise NotFoundError(ErrorCode.ALERT_CONTROL_UNSUPPORTED)
        result = await control_stub.check_status(command_id)
        command.status = result["status"]
        if result["status"] == "acknowledged":
            command.acknowledged_at = datetime.utcnow()
        await session.flush()
        return command
