import uuid
from datetime import datetime
from typing import List, Optional
import structlog
from .definitions import obtener_definicion
from .event_store import EventStore
from .errors import (
    TransicionNoPermitidaError,
    PrecondicionFallidaError,
    RolNoAutorizadoError,
)
from ..models.commands import EjecutarComando
from ..models.events import EventoBase
from ..models.workflow import (
    WorkflowDefinition,
    Transicion,
    DestinoFijo,
    DestinoEleccion,
    DestinoParalelo,
    DestinoFinalizacionRama,
)
from .rule_evaluator import evaluar_regla

logger = structlog.get_logger("engine")


class MotorEstado:
    def __init__(self, event_store: EventStore):
        self.event_store = event_store

    async def reconstruir_estado(self, contenedor_id: str) -> dict:
        eventos = await self.event_store.obtener_eventos(contenedor_id)
        estado = {"responsable_rol": None, "permiso": None}
        metadatos = {}
        contenido = {}
        workflow_id = None
        uniones_pendientes: dict = {}

        for ev in eventos:
            if ev.event_type == "ContenedorCreado":
                metadatos.update(ev.payload.get("metadatos", {}))
                contenido.update(ev.payload.get("contenido", {}))
                workflow_id = ev.workflow_id
                estado = ev.payload.get("estado_inicial", estado)
            elif ev.event_type == "EstadoCambiado":
                estado = ev.payload.get("nuevo_estado", estado)
                if "metadatos" in ev.payload:
                    metadatos.update(ev.payload["metadatos"])
                if "contenido" in ev.payload:
                    contenido.update(ev.payload["contenido"])
                workflow_id = ev.workflow_id or workflow_id
            elif ev.event_type == "UnionPendiente":
                uniones_pendientes[ev.payload["union_id"]] = {
                    "meta": ev.payload["meta_regla"],
                    "ramas": ev.payload["ramas"],
                    "ramas_completadas": [],
                    "transicion_union": ev.payload.get("transicion_union"),
                }
            elif ev.event_type == "RamaCompletada":
                uid = ev.payload["union_id"]
                if uid in uniones_pendientes:
                    uniones_pendientes[uid]["ramas_completadas"].append(
                        ev.payload["rama_id"]
                    )

        ramas_activas = []
        for uid, uni in uniones_pendientes.items():
            todas = {r["rama_id"] for r in uni.get("ramas", [])}
            completadas = set(uni.get("ramas_completadas", []))
            pendientes = todas - completadas
            for r in uni.get("ramas", []):
                if r["rama_id"] in pendientes:
                    ramas_activas.append(r["estado"])

        return {
            "estado_actual": estado,
            "metadatos": metadatos,
            "contenido": contenido,
            "workflow_id": workflow_id,
            "uniones_pendientes": uniones_pendientes,
            "ramas_activas": ramas_activas,
            "version": len(eventos),
        }

    async def ejecutar_comando(
        self,
        contenedor_id: str,
        comando: EjecutarComando,
        actor_id: str,
        roles_usuario: List[str],
        correlation_id: Optional[str] = None,
    ) -> dict:
        estado_actual = await self.reconstruir_estado(contenedor_id)
        log = logger.bind(
            contenedor_id=contenedor_id,
            accion=comando.accion,
            correlation_id=correlation_id,
            estado_actual=estado_actual.get("estado_actual"),
            workflow_id=estado_actual.get("workflow_id"),
        )
        log.info("ejecutar_comando", version=estado_actual.get("version"))

        workflow = await obtener_definicion(
            self.event_store.pool,
            estado_actual.get("workflow_id", ""),
        )

        transicion = self._buscar_transicion(
            workflow, estado_actual["estado_actual"], comando.accion,
            roles_usuario=roles_usuario,
            ramas_activas=estado_actual.get("ramas_activas", []),
        )
        if not transicion:
            auto_candidates = self._buscar_transiciones_automaticas(
                workflow, estado_actual["estado_actual"]
            )
            for c in auto_candidates:
                try:
                    self._validar_precondiciones(c, estado_actual)
                    transicion = c
                    break
                except PrecondicionFallidaError:
                    continue
        if not transicion:
            log.warning("transicion_no_encontrada")
            raise TransicionNoPermitidaError(
                str(estado_actual["estado_actual"]), comando.accion
            )

        self._validar_autorizacion(transicion, roles_usuario)
        self._validar_precondiciones(transicion, estado_actual)

        eventos = self._resolver_destinos(
            transicion,
            contenedor_id,
            workflow,
            actor_id,
            estado_actual,
            comando.datos,
        )

        ultima_version = await self.event_store.ultima_version(contenedor_id)
        for i, ev in enumerate(eventos):
            ev.version = ultima_version + i + 1
            ev.correlation_id = correlation_id

        await self.event_store.guardar_eventos(eventos)
        log.info("eventos_persistidos", cantidad=len(eventos))

        trans_auto = await self._ejecutar_automaticas_si_aplica(
            contenedor_id, correlation_id
        )
        total = len(eventos) + len(trans_auto)
        log.info("comando_completado", eventos_generados=total)

        return {
            "mensaje": "Comando ejecutado",
            "eventos_generados": total,
            "nuevos_eventos": [e.event_id for e in eventos + trans_auto],
        }

    async def _ejecutar_automaticas_si_aplica(
        self, contenedor_id: str, correlation_id: Optional[str] = None
    ) -> List[EventoBase]:
        eventos_generados: List[EventoBase] = []
        while True:
            estado_actual = await self.reconstruir_estado(contenedor_id)
            workflow = await obtener_definicion(
                self.event_store.pool,
                estado_actual.get("workflow_id", ""),
            )
            candidatas = self._buscar_transiciones_automaticas(
                workflow, estado_actual["estado_actual"]
            )
            if not candidatas:
                break

            trans_auto = None
            for c in candidatas:
                try:
                    self._validar_precondiciones(c, estado_actual)
                    trans_auto = c
                    break
                except PrecondicionFallidaError:
                    continue

            if not trans_auto:
                break

            eventos = self._resolver_destinos(
                trans_auto,
                contenedor_id,
                workflow,
                "sistema",
                estado_actual,
                {},
            )

            ultima_version = await self.event_store.ultima_version(contenedor_id)
            for i, ev in enumerate(eventos):
                ev.version = ultima_version + i + 1
                ev.correlation_id = correlation_id

            await self.event_store.guardar_eventos(eventos)
            eventos_generados.extend(eventos)

        return eventos_generados

    def _buscar_transicion(
        self, wf: WorkflowDefinition, estado: dict, accion: str,
        roles_usuario: Optional[List[str]] = None, ramas_activas: Optional[list] = None,
    ) -> Optional[Transicion]:
        estados_a_probar = [estado]
        if ramas_activas:
            estados_a_probar.extend(ramas_activas)

        for edo in estados_a_probar:
            for t in wf.transiciones:
                if t.disparador.tipo in ("union", "automatico"):
                    continue
                if not (t.origen and t.disparador.tipo == "manual" and t.disparador.accion == accion):
                    continue
                if t.origen.responsable_rol == edo.get("responsable_rol") and \
                   t.origen.permiso == edo.get("permiso"):
                    if roles_usuario and t.origen.responsable_rol not in ("sistema", "cliente"):
                        if t.origen.responsable_rol in roles_usuario:
                            return t
                    else:
                        return t
        return None

    def _buscar_transiciones_automaticas(
        self, wf: WorkflowDefinition, estado: dict
    ) -> List[Transicion]:
        candidatas = []
        for t in wf.transiciones:
            if t.disparador.tipo == "union":
                continue
            if t.disparador.tipo == "automatico":
                if (
                    t.origen
                    and t.origen.responsable_rol == estado.get("responsable_rol")
                    and t.origen.permiso == estado.get("permiso")
                ):
                    candidatas.append(t)
        return candidatas

    def _validar_autorizacion(self, t: Transicion, roles_usuario: List[str]) -> None:
        if t.origen and t.origen.responsable_rol not in ("sistema", "cliente"):
            if t.origen.responsable_rol not in roles_usuario:
                raise RolNoAutorizadoError(
                    t.origen.responsable_rol, roles_usuario
                )

    def _validar_precondiciones(self, t: Transicion, estado: dict) -> None:
        contexto = {
            "metadatos": estado.get("metadatos", {}),
            "contenido": estado.get("contenido", {}),
        }
        for p in t.precondiciones:
            if p.tipo == "regla":
                if not evaluar_regla(p.expresion, contexto):
                    raise PrecondicionFallidaError(
                        p.mensaje_error
                    )

    def _resolver_destinos(
        self,
        t: Transicion,
        contenedor_id: str,
        workflow: WorkflowDefinition,
        actor_id: str,
        estado: dict,
        datos: dict,
    ) -> List[EventoBase]:
        eventos: List[EventoBase] = []
        base = {
            "aggregate_id": contenedor_id,
            "workflow_id": workflow.workflow_id,
            "actor_id": actor_id,
            "timestamp": datetime.utcnow(),
        }

        dest = t.destino
        if isinstance(dest, DestinoFijo):
            eventos.append(
                EventoBase(
                    event_type="EstadoCambiado",
                    payload={
                        "nuevo_estado": dest.nuevo_estado.model_dump(),
                        "transicion_id": t.id,
                        "metadatos": estado.get("metadatos"),
                        "contenido": datos.get("contenido", estado.get("contenido")),
                    },
                    **base,
                )
            )

        elif isinstance(dest, DestinoEleccion):
            elegido = datos.get("responsable_elegido_id")
            if not elegido:
                raise PrecondicionFallidaError(
                    "Debe seleccionar un responsable"
                )
            nuevo_estado = {
                "responsable_rol": elegido,
                "permiso": dest.nuevo_permiso,
            }
            eventos.append(
                EventoBase(
                    event_type="EstadoCambiado",
                    payload={
                        "nuevo_estado": nuevo_estado,
                        "transicion_id": t.id,
                        "datos_accion": datos,
                    },
                    **base,
                )
            )

        elif isinstance(dest, DestinoParalelo):
            union_id = str(uuid.uuid4())
            ramas_ids = []
            for rama in dest.ramas:
                rama_id = str(uuid.uuid4())
                ramas_ids.append(rama_id)
                eventos.append(
                    EventoBase(
                        event_type="EstadoCambiado",
                        payload={
                            "nuevo_estado": rama.model_dump(),
                            "transicion_id": t.id,
                            "union_id": union_id,
                            "rama_id": rama_id,
                            "datos_accion": datos,
                        },
                        **base,
                    )
                )
            eventos.append(
                EventoBase(
                    event_type="UnionPendiente",
                    payload={
                        "union_id": union_id,
                        "meta_regla": dest.meta_regla_union,
                        "ramas": [
                            {"rama_id": rid, "estado": r.model_dump()}
                            for rid, r in zip(ramas_ids, dest.ramas)
                        ],
                        "transicion_union": dest.transicion_union,
                    },
                    **base,
                )
            )

        elif isinstance(dest, DestinoFinalizacionRama):
            union_id = datos.get("union_id")
            rama_id = datos.get("rama_id")
            eventos.append(
                EventoBase(
                    event_type="RamaCompletada",
                    payload={
                        "union_id": union_id,
                        "rama_id": rama_id,
                        "transicion_id": t.id,
                    },
                    **base,
                )
            )
            uniones = estado.get("uniones_pendientes", {})
            if union_id in uniones:
                uni = uniones[union_id]
                ramas_completadas = set(uni.get("ramas_completadas", []))
                ramas_completadas.add(rama_id)
                todas_ramas = {r["rama_id"] for r in uni.get("ramas", [])}
                if uni["meta"] == "AND" and ramas_completadas == todas_ramas:
                    eventos.append(
                        EventoBase(
                            event_type="UnionCompletada",
                            payload={"union_id": union_id},
                            **base,
                        )
                    )
                    trans_union_id = uni.get("transicion_union")
                    if trans_union_id:
                        t_union = next(
                            (tr for tr in workflow.transiciones if tr.id == trans_union_id),
                            None,
                        )
                        if t_union and isinstance(t_union.destino, DestinoFijo):
                            eventos.append(
                                EventoBase(
                                    event_type="EstadoCambiado",
                                    payload={
                                        "nuevo_estado": t_union.destino.nuevo_estado.model_dump(),
                                        "transicion_id": t_union.id,
                                    },
                                    **base,
                                )
                            )

        return eventos
