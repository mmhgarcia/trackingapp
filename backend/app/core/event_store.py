import json
import asyncpg
from typing import List
from ..models.events import EventoBase


class EventStore:
    def __init__(self, pool: asyncpg.Pool):
        self.pool = pool

    async def guardar_eventos(self, eventos: List[EventoBase]) -> None:
        async with self.pool.acquire() as conn:
            async with conn.transaction():
                for evt in eventos:
                    await conn.execute(
                        """
                        INSERT INTO events
                            (event_id, aggregate_id, version, event_type, payload,
                             timestamp, actor_id, workflow_id, correlation_id, metadata)
                        VALUES ($1, $2, $3, $4, $5::jsonb, $6, $7, $8, $9, $10::jsonb)
                        """,
                        evt.event_id,
                        evt.aggregate_id,
                        evt.version,
                        evt.event_type,
                        json.dumps(evt.payload),
                        evt.timestamp,
                        evt.actor_id,
                        evt.workflow_id,
                        evt.correlation_id,
                        json.dumps(evt.metadata),
                    )

    async def obtener_eventos(self, aggregate_id: str) -> List[EventoBase]:
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT * FROM events WHERE aggregate_id = $1 ORDER BY version",
                aggregate_id,
            )
            result = []
            for r in rows:
                data = dict(r)
                for field in ("payload", "metadata"):
                    if isinstance(data.get(field), str):
                        data[field] = json.loads(data[field])
                result.append(EventoBase(**data))
            return result

    async def ultima_version(self, aggregate_id: str) -> int:
        async with self.pool.acquire() as conn:
            row = await conn.fetchval(
                "SELECT COALESCE(MAX(version), 0) FROM events WHERE aggregate_id = $1",
                aggregate_id,
            )
            return row
