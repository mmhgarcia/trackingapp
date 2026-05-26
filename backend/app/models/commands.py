from pydantic import BaseModel
from typing import Any, Dict, Optional


class EjecutarComando(BaseModel):
    accion: str
    datos: Dict[str, Any] = {}


class CrearContenedor(BaseModel):
    workflow_id: str
    metadatos: Dict[str, Any] = {}
    contenido: Dict[str, Any] = {}
    actor_id: Optional[str] = None
