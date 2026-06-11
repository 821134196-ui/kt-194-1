from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette import status
from starlette.responses import JSONResponse

from app.common.errors import ErrorCode, ERROR_MESSAGES
from app.common.middleware import RequestTraceMiddleware
from app.config import settings


@asynccontextmanager
async def lifespan(application: FastAPI):
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(RequestTraceMiddleware)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "code": ErrorCode.COMMON_INVALID_PARAM,
            "message": ERROR_MESSAGES[ErrorCode.COMMON_INVALID_PARAM],
            "data": {"errors": str(exc)},
        },
    )


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "code": ErrorCode.COMMON_INTERNAL_ERROR,
            "message": ERROR_MESSAGES[ErrorCode.COMMON_INTERNAL_ERROR],
            "data": None,
        },
    )


from app.building.router import router as building_router
from app.gateway.router import router as gateway_router
from app.energy.router import router as energy_router
from app.carbon.router import router as carbon_router
from app.alert.router import router as alert_router
from app.billing.router import router as billing_router
from app.report.router import router as report_router

app.include_router(building_router, prefix="/api/v1/building", tags=["建筑与计量点模型"])
app.include_router(gateway_router, prefix="/api/v1/gateway", tags=["采集网关"])
app.include_router(energy_router, prefix="/api/v1/energy", tags=["能耗聚合引擎"])
app.include_router(carbon_router, prefix="/api/v1/carbon", tags=["碳排核算"])
app.include_router(alert_router, prefix="/api/v1/alert", tags=["告警与策略"])
app.include_router(billing_router, prefix="/api/v1/billing", tags=["账单分摊"])
app.include_router(report_router, prefix="/api/v1/report", tags=["报表与开放"])


@app.get("/health")
async def health_check():
    return {"status": "ok"}
