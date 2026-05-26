from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Union, Literal


class Estado(BaseModel):
    responsable_rol: str
    permiso: str


class PrecondicionRegla(BaseModel):
    tipo: Literal["regla"] = "regla"
    expresion: str
    resultado_true: Optional[str] = None
    resultado_false: Optional[str] = None
    mensaje_error: str = "No se cumplen las condiciones"


class PrecondicionEleccion(BaseModel):
    tipo: Literal["eleccion"] = "eleccion"
    dominio_rol: str
    mensaje_error: str = "Debe seleccionar un responsable valido"


Precondicion = Union[PrecondicionRegla, PrecondicionEleccion]


class DisparadorManual(BaseModel):
    tipo: Literal["manual"] = "manual"
    accion: str


class DisparadorAutomatico(BaseModel):
    tipo: Literal["automatico"] = "automatico"


class DisparadorUnion(BaseModel):
    tipo: Literal["union"] = "union"
    transiciones_ramas: List[str]


Disparador = Union[DisparadorManual, DisparadorAutomatico, DisparadorUnion]


class DestinoFijo(BaseModel):
    tipo: Literal["fijo"] = "fijo"
    nuevo_estado: Estado


class DestinoEleccion(BaseModel):
    tipo: Literal["eleccion_usuario"] = "eleccion_usuario"
    dominio_direccionamiento: Dict[str, Any]
    nuevo_permiso: str


class DestinoParalelo(BaseModel):
    tipo: Literal["paralelo"] = "paralelo"
    ramas: List[Estado]
    meta_regla_union: Literal["AND", "OR"] = "AND"
    transicion_union: str


class DestinoFinalizacionRama(BaseModel):
    tipo: Literal["finalizacion_rama"] = "finalizacion_rama"


Destino = Union[DestinoFijo, DestinoEleccion, DestinoParalelo, DestinoFinalizacionRama]


class Transicion(BaseModel):
    id: str
    origen: Optional[Estado] = None
    disparador: Disparador
    precondiciones: List[Precondicion] = []
    destino: Destino


class WorkflowDefinition(BaseModel):
    workflow_id: str
    version: str
    roles: List[str]
    estado_inicial: Estado
    transiciones: List[Transicion]
