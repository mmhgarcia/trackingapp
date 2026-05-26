import uuid
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
import base64
import json
from asyncpg import Pool
from ..models.commands import EjecutarComando, CrearContenedor
from ..models.events import EventoBase
from ..core.event_store import EventStore
from ..core.engine import MotorEstado
from ..core.errors import DomainError, WorkflowNotFoundError
from .dependencies import get_pool, get_event_store, get_motor, get_correlation_id

router = APIRouter()


@router.post("/login")
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    valid_users = {
        "admin": {"roles": ["admin", "sistema"]},
        "comercial": {"roles": ["comercial", "ejecutivo_junior"]},
    }
    
    if form_data.username not in valid_users:
        raise HTTPException(status_code=400, detail="Usuario no encontrado. Usa 'admin' o 'comercial'.")
        
    # Crear un mock token JWT que el frontend pueda decodificar
    header = base64.urlsafe_b64encode(b'{"alg":"HS256","typ":"JWT"}').decode('utf-8').rstrip('=')
    payload_dict = {"sub": form_data.username, "roles": valid_users[form_data.username]["roles"]}
    payload = base64.urlsafe_b64encode(json.dumps(payload_dict).encode('utf-8')).decode('utf-8').rstrip('=')
    token = f"{header}.{payload}.mock_signature"
    
    return {"access_token": token, "token_type": "bearer"}


@router.get("/health")
async def health(pool: Pool = Depends(get_pool)):
    try:
        async with pool.acquire() as conn:
            await conn.fetchval("SELECT 1")
        return {"status": "ok", "database": "connected"}
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Database error: {e}")


@router.post("/contenedores")
async def crear_contenedor(
    cmd: CrearContenedor,
    motor: MotorEstado = Depends(get_motor),
    event_store: EventStore = Depends(get_event_store),
    pool: Pool = Depends(get_pool),
    correlation_id: str = Depends(get_correlation_id),
):
    from ..core.definitions import obtener_definicion

    try:
        wf = await obtener_definicion(pool, cmd.workflow_id)
    except WorkflowNotFoundError as e:
        raise HTTPException(status_code=404, detail=e.message)

    contenedor_id = f"{cmd.workflow_id}-{uuid.uuid4().hex[:8].upper()}"

    evento_creacion = EventoBase(
        event_type="ContenedorCreado",
        aggregate_id=contenedor_id,
        version=1,
        workflow_id=cmd.workflow_id,
        actor_id=cmd.actor_id or "sistema",
        correlation_id=correlation_id,
        payload={
            "metadatos": cmd.metadatos,
            "contenido": cmd.contenido,
            "estado_inicial": wf.estado_inicial.model_dump(),
        },
    )

    await event_store.guardar_eventos([evento_creacion])

    class ComandoAuto:
        accion = ""
        datos = {}

    try:
        await motor.ejecutar_comando(
            contenedor_id,
            EjecutarComando(accion="", datos={}),
            actor_id="sistema",
            roles_usuario=["sistema"],
            correlation_id=correlation_id,
        )
    except DomainError:
        pass

    return {
        "contenedor_id": contenedor_id,
        "workflow_id": cmd.workflow_id,
        "estado_inicial": wf.estado_inicial.model_dump(),
    }


@router.post("/contenedores/{contenedor_id}/comandos")
async def ejecutar_comando(
    contenedor_id: str,
    comando: EjecutarComando,
    motor: MotorEstado = Depends(get_motor),
    correlation_id: str = Depends(get_correlation_id),
):
    try:
        resultado = await motor.ejecutar_comando(
            contenedor_id,
            comando,
            actor_id="usuario_mock",
            roles_usuario=["ejecutivo_junior", "ejecutivo_senior"],
            correlation_id=correlation_id,
        )
        return resultado
    except DomainError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)
