import pytest
import pytest_asyncio
import asyncpg
from app.config import DATABASE_URL
from app.core.event_store import EventStore
from app.core.engine import MotorEstado
from app.models.events import EventoBase


@pytest_asyncio.fixture
async def pool():
    p = await asyncpg.create_pool(DATABASE_URL, min_size=1, max_size=2)
    yield p
    await p.close()


@pytest_asyncio.fixture
async def event_store(pool):
    return EventStore(pool)


@pytest_asyncio.fixture
async def motor(event_store):
    return MotorEstado(event_store)


@pytest_asyncio.fixture
async def contenedor_base(motor, event_store):
    import uuid
    cid = f"TEST-BASE-{uuid.uuid4().hex[:8]}"
    ev = EventoBase(
        event_type="ContenedorCreado",
        aggregate_id=cid,
        version=1,
        workflow_id="cotizacion_v1",
        actor_id="sistema",
        payload={
            "metadatos": {"monto_estimado": 10000, "tipo_cliente": "pyme"},
            "contenido": {"tiene_items_complejos": False, "items_cotizados": []},
            "estado_inicial": {"responsable_rol": "sistema", "permiso": "clasificar"},
        },
    )
    await event_store.guardar_eventos([ev])
    return cid
