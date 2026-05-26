from fastapi import Request
from ..core.event_store import EventStore
from ..core.engine import MotorEstado


async def get_pool(request: Request):
    return request.app.state.pool


async def get_event_store(request: Request) -> EventStore:
    return request.app.state.event_store


async def get_motor(request: Request) -> MotorEstado:
    return MotorEstado(request.app.state.event_store)


async def get_correlation_id(request: Request) -> str:
    return request.state.correlation_id
