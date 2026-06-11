import json
from datetime import date

from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.carbon.models import EmissionFactor, CarbonEmission, CarbonAggregate
from app.carbon.schemas import (
    EmissionFactorCreate,
    EmissionFactorUpdate,
    CarbonCalculationRequest,
    CarbonEmissionOut,
    CarbonAggregateOut,
    CarbonIntensityOut,
    FactorVersionInfo,
)
from app.common.errors import ErrorCode
from app.common.exceptions import NotFoundError, DuplicateError, AppException


class EmissionFactorService:
    @staticmethod
    async def create_factor(session: AsyncSession, data: EmissionFactorCreate) -> EmissionFactor:
        existing = await session.execute(
            select(EmissionFactor).where(EmissionFactor.factor_code == data.factor_code)
        )
        if existing.scalar_one_or_none():
            raise DuplicateError(ErrorCode.CARBON_FACTOR_VERSION_CONFLICT)

        overlap_conds = [
            EmissionFactor.scope == data.scope,
            EmissionFactor.fuel_type == data.fuel_type,
            EmissionFactor.region == data.region,
            EmissionFactor.valid_from <= (data.valid_to if data.valid_to else date.max),
            (EmissionFactor.valid_to.is_(None)) | (EmissionFactor.valid_to >= data.valid_from),
        ]
        overlap_result = await session.execute(select(EmissionFactor).where(and_(*overlap_conds)))
        if overlap_result.scalar_one_or_none():
            raise DuplicateError(ErrorCode.CARBON_FACTOR_OVERLAP)

        factor = EmissionFactor(
            factor_code=data.factor_code,
            name=data.name,
            scope=data.scope,
            fuel_type=data.fuel_type,
            region=data.region,
            factor_value=data.factor_value,
            unit=data.unit,
            version=data.version,
            valid_from=data.valid_from,
            valid_to=data.valid_to,
            source=data.source,
        )
        session.add(factor)
        await session.flush()
        return factor

    @staticmethod
    async def update_factor(session: AsyncSession, factor_id: int, data: EmissionFactorUpdate) -> EmissionFactor:
        factor = await EmissionFactorService.get_factor(session, factor_id)
        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(factor, field, value)
        await session.flush()
        return factor

    @staticmethod
    async def get_factor(session: AsyncSession, factor_id: int) -> EmissionFactor:
        result = await session.execute(select(EmissionFactor).where(EmissionFactor.id == factor_id))
        factor = result.scalar_one_or_none()
        if not factor:
            raise NotFoundError(ErrorCode.CARBON_FACTOR_NOT_FOUND)
        return factor

    @staticmethod
    async def list_factors(
        session: AsyncSession, scope: int | None = None, fuel_type: str | None = None, is_active: bool | None = None
    ) -> list[EmissionFactor]:
        query = select(EmissionFactor)
        if scope is not None:
            query = query.where(EmissionFactor.scope == scope)
        if fuel_type is not None:
            query = query.where(EmissionFactor.fuel_type == fuel_type)
        if is_active is not None:
            query = query.where(EmissionFactor.is_active == is_active)
        result = await session.execute(query.order_by(EmissionFactor.id.desc()))
        return list(result.scalars().all())

    @staticmethod
    async def get_effective_factor(
        session: AsyncSession, scope: int, fuel_type: str, region: str, target_date: date
    ) -> EmissionFactor:
        query = select(EmissionFactor).where(
            and_(
                EmissionFactor.scope == scope,
                EmissionFactor.fuel_type == fuel_type,
                EmissionFactor.region == region,
                EmissionFactor.is_active == True,
                EmissionFactor.valid_from <= target_date,
                (EmissionFactor.valid_to.is_(None)) | (EmissionFactor.valid_to >= target_date),
            )
        ).order_by(EmissionFactor.version.desc())
        result = await session.execute(query)
        factor = result.scalar_one_or_none()
        if not factor:
            raise NotFoundError(ErrorCode.CARBON_CALCULATION_NO_FACTOR)
        return factor

    @staticmethod
    async def get_factor_versions(session: AsyncSession, factor_code: str) -> list[FactorVersionInfo]:
        result = await session.execute(
            select(EmissionFactor)
            .where(EmissionFactor.factor_code == factor_code)
            .order_by(EmissionFactor.version.desc())
        )
        factors = list(result.scalars().all())
        return [
            FactorVersionInfo(
                factor_code=f.factor_code,
                current_version=f.version,
                valid_from=f.valid_from,
                valid_to=f.valid_to,
                is_active=f.is_active,
            )
            for f in factors
        ]


class CarbonCalculationService:
    @staticmethod
    async def calculate_emission(session: AsyncSession, req: CarbonCalculationRequest) -> CarbonEmission:
        from app.energy.models import EnergyAggregate

        agg_result = await session.execute(
            select(EnergyAggregate).where(
                and_(
                    EnergyAggregate.struct_id == req.struct_id,
                    EnergyAggregate.period_start >= req.period_start,
                    EnergyAggregate.period_end <= req.period_end,
                )
            )
        )
        energy_aggs = list(agg_result.scalars().all())

        consumption_value = sum(ea.value for ea in energy_aggs)
        consumption_unit = energy_aggs[0].unit if energy_aggs else "kWh"

        factor = await EmissionFactorService.get_effective_factor(
            session, req.scope, req.fuel_type, req.region, req.period_start
        )

        emission_value = consumption_value * factor.factor_value

        remark = json.dumps({
            "factor_code": factor.factor_code,
            "factor_value": factor.factor_value,
            "factor_version": factor.version,
            "consumption_value": consumption_value,
            "formula": "emission = consumption × factor",
        }, ensure_ascii=False)

        emission = CarbonEmission(
            struct_id=req.struct_id,
            factor_id=factor.id,
            scope=req.scope,
            period_start=req.period_start,
            period_end=req.period_end,
            consumption_value=consumption_value,
            consumption_unit=consumption_unit,
            emission_value=emission_value,
            calculation_remark=remark,
        )
        session.add(emission)
        await session.flush()
        return emission

    @staticmethod
    async def aggregate_emissions(
        session: AsyncSession, struct_id: int, scope: int, period_type: str, period_date: date
    ) -> CarbonAggregate:
        if period_type == "day":
            period_start = period_date
            period_end = period_date
        elif period_type == "month":
            if period_date.month == 12:
                period_end = date(period_date.year + 1, 1, 1)
            else:
                period_end = date(period_date.year, period_date.month + 1, 1)
            period_start = date(period_date.year, period_date.month, 1)
        elif period_type == "year":
            period_start = date(period_date.year, 1, 1)
            period_end = date(period_date.year + 1, 1, 1)
        else:
            raise AppException(ErrorCode.CARBON_AGGREGATION_MISMATCH)

        result = await session.execute(
            select(func.sum(CarbonEmission.emission_value)).where(
                and_(
                    CarbonEmission.struct_id == struct_id,
                    CarbonEmission.scope == scope,
                    CarbonEmission.period_start >= period_start,
                    CarbonEmission.period_end <= period_end,
                )
            )
        )
        total_emission = result.scalar() or 0.0

        from app.building.models import BuildingStruct
        struct_result = await session.execute(select(BuildingStruct).where(BuildingStruct.id == struct_id))
        struct = struct_result.scalar_one_or_none()
        area_sqm = struct.area_sqm if struct and hasattr(struct, "area_sqm") else 0.0

        emission_intensity = total_emission / area_sqm if area_sqm > 0 else 0.0

        existing = await session.execute(
            select(CarbonAggregate).where(
                and_(
                    CarbonAggregate.struct_id == struct_id,
                    CarbonAggregate.period_type == period_type,
                    CarbonAggregate.period_date == period_date,
                )
            )
        )
        aggregate = existing.scalar_one_or_none()

        if aggregate:
            aggregate.total_emission = total_emission
            aggregate.emission_intensity = emission_intensity
            aggregate.area_sqm = area_sqm
        else:
            aggregate = CarbonAggregate(
                struct_id=struct_id,
                scope=scope,
                period_type=period_type,
                period_date=period_date,
                total_emission=total_emission,
                emission_intensity=emission_intensity,
                area_sqm=area_sqm,
            )
            session.add(aggregate)

        await session.flush()
        return aggregate

    @staticmethod
    async def get_intensity(session: AsyncSession, struct_id: int, scope: int) -> CarbonIntensityOut:
        from app.building.models import BuildingStruct

        struct_result = await session.execute(select(BuildingStruct).where(BuildingStruct.id == struct_id))
        struct = struct_result.scalar_one_or_none()
        if not struct:
            raise NotFoundError(ErrorCode.BUILDING_STRUCT_NOT_FOUND)

        struct_name = struct.name if hasattr(struct, "name") else ""
        area_sqm = struct.area_sqm if hasattr(struct, "area_sqm") else 0.0

        result = await session.execute(
            select(func.sum(CarbonEmission.emission_value)).where(
                and_(
                    CarbonEmission.struct_id == struct_id,
                    CarbonEmission.scope == scope,
                )
            )
        )
        total_emission = result.scalar() or 0.0
        emission_intensity = total_emission / area_sqm if area_sqm > 0 else 0.0

        return CarbonIntensityOut(
            struct_id=struct_id,
            struct_name=struct_name,
            scope=scope,
            total_emission=total_emission,
            area_sqm=area_sqm,
            emission_intensity=emission_intensity,
        )

    @staticmethod
    async def query_emissions(
        session: AsyncSession,
        struct_id: int | None = None,
        scope: int | None = None,
        start: date | None = None,
        end: date | None = None,
    ) -> list[CarbonEmissionOut]:
        query = select(CarbonEmission)
        conditions = []
        if struct_id is not None:
            conditions.append(CarbonEmission.struct_id == struct_id)
        if scope is not None:
            conditions.append(CarbonEmission.scope == scope)
        if start is not None:
            conditions.append(CarbonEmission.period_start >= start)
        if end is not None:
            conditions.append(CarbonEmission.period_end <= end)
        if conditions:
            query = query.where(and_(*conditions))
        query = query.order_by(CarbonEmission.id.desc())
        result = await session.execute(query)
        emissions = list(result.scalars().all())
        return [CarbonEmissionOut.model_validate(e) for e in emissions]

    @staticmethod
    async def query_aggregates(
        session: AsyncSession,
        struct_id: int | None = None,
        period_type: str | None = None,
        start: date | None = None,
        end: date | None = None,
    ) -> list[CarbonAggregateOut]:
        query = select(CarbonAggregate)
        conditions = []
        if struct_id is not None:
            conditions.append(CarbonAggregate.struct_id == struct_id)
        if period_type is not None:
            conditions.append(CarbonAggregate.period_type == period_type)
        if start is not None:
            conditions.append(CarbonAggregate.period_date >= start)
        if end is not None:
            conditions.append(CarbonAggregate.period_date <= end)
        if conditions:
            query = query.where(and_(*conditions))
        query = query.order_by(CarbonAggregate.id.desc())
        result = await session.execute(query)
        aggregates = list(result.scalars().all())
        return [CarbonAggregateOut.model_validate(a) for a in aggregates]
