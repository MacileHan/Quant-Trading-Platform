from __future__ import annotations

from fastapi import Request

from app.broker.paper import PaperBroker


def get_paper_broker(request: Request) -> PaperBroker:
    return request.app.state.paper_broker
