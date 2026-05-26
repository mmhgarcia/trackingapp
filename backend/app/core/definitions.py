import json
import asyncpg
from typing import Optional
from ..models.workflow import WorkflowDefinition

_cache: dict[str, WorkflowDefinition] = {}


async def obtener_definicion(
    pool: asyncpg.Pool,
    workflow_id: str,
    version: Optional[str] = None,
) -> WorkflowDefinition:
    cache_key = f"{workflow_id}:{version or 'latest'}"
    if cache_key in _cache:
        return _cache[cache_key]

    async with pool.acquire() as conn:
        if version:
            row = await conn.fetchrow(
                "SELECT definicion FROM workflows WHERE workflow_id = $1 AND version = $2 AND activo = true",
                workflow_id,
                version,
            )
        else:
            row = await conn.fetchrow(
                "SELECT definicion FROM workflows WHERE workflow_id = $1 AND activo = true ORDER BY version DESC LIMIT 1",
                workflow_id,
            )

    if not row:
        from .errors import WorkflowNotFoundError

        raise WorkflowNotFoundError(workflow_id, version)

    definicion = row["definicion"]
    if isinstance(definicion, str):
        definicion = json.loads(definicion)
    wf = WorkflowDefinition(**definicion)
    _cache[cache_key] = wf
    return wf


def invalidar_cache(workflow_id: Optional[str] = None) -> None:
    global _cache
    if workflow_id:
        _cache = {k: v for k, v in _cache.items() if k.startswith(f"{workflow_id}:")}
    else:
        _cache = {}
