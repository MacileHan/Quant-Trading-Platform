from fastapi import APIRouter

from app.config import settings

router = APIRouter(prefix="/system", tags=["system"])


@router.get("/live-broker")
def live_broker_status() -> dict:
    """实盘适配器占位说明（未接券商 API）。"""
    return {
        "live_ready": False,
        "environment": settings.app_environment,
        "hint": "LiveBroker 尚未接入；仅使用纸交易 PaperBroker。",
    }
