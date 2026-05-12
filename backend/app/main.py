from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select

from app.broker.live import LiveBroker
from app.broker.paper import PaperBroker
from app.config import settings
from app.database import SessionLocal, engine
from app.models import Account, Base
from app.openapi_i18n import build_openapi_schema, clear_openapi_cache
from app.routers import (
    accounts,
    auth,
    backtest,
    bars,
    data,
    health,
    integrations,
    market,
    orders,
    strategies,
    system,
)
from app.services.market_data import MarketDataService
from app.swagger_docs import get_swagger_ui_html_i18n


@asynccontextmanager
async def lifespan(app: FastAPI):
    clear_openapi_cache()
    market = MarketDataService()
    app.state.market_data = market
    app.state.paper_broker = PaperBroker(market)
    app.state.live_broker = LiveBroker()

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        row = db.execute(select(Account).where(Account.name == "default")).scalar_one_or_none()
        if not row:
            db.add(Account(name="default", cash=settings.default_starting_cash))
            db.commit()

    scheduler = None
    if settings.bar_db_retention_days > 0:
        from apscheduler.schedulers.background import BackgroundScheduler

        from app.jobs.prune_bars import prune_job

        scheduler = BackgroundScheduler()
        scheduler.add_job(
            prune_job,
            "cron",
            hour=settings.bar_prune_cron_hour,
            minute=settings.bar_prune_cron_minute,
            id="prune_bars_db_age",
            replace_existing=True,
        )
        scheduler.start()

    try:
        yield
    finally:
        if scheduler is not None:
            scheduler.shutdown(wait=False)


api = APIRouter(prefix="/api")
api.include_router(health.router)
api.include_router(system.router)
api.include_router(auth.router)
api.include_router(data.router)
api.include_router(bars.router)
api.include_router(backtest.router)
api.include_router(accounts.router)
api.include_router(orders.router)
api.include_router(market.router)
api.include_router(strategies.router)
api.include_router(integrations.router)

app = FastAPI(
    title="Quant Trading Platform",
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(api)


@app.get("/openapi.json", include_in_schema=False)
def openapi_json_en() -> JSONResponse:
    return JSONResponse(content=build_openapi_schema(app, "en"))


@app.get("/openapi.zh.json", include_in_schema=False)
def openapi_json_zh() -> JSONResponse:
    return JSONResponse(content=build_openapi_schema(app, "zh"))


@app.get("/docs", include_in_schema=False)
def swagger_ui_html():
    return get_swagger_ui_html_i18n(
        title="Quant Trading Platform — API Docs / 接口文档",
    )


@app.get("/")
def root() -> dict[str, str]:
    return {
        "docs": "/docs",
        "api_health": "/api/health",
        "bars": "/api/bars?symbol=AAPL&timeframe=1d",
        "data_ingest": "/api/data/ingest",
        "auth_login": "/api/auth/login",
        "strategies": "/api/strategies",
        "data_ingest_mock": "/api/data/ingest-mock",
        "data_ingest_cn": "/api/data/ingest-cn",
        "backtest_sma": "/api/backtest/sma",
        "live_broker": "/api/system/live-broker",
    }
