import uuid as _uuid
import pytest
from app.core.engine import MotorEstado
from app.models.commands import EjecutarComando
from app.core.errors import (
    TransicionNoPermitidaError,
    PrecondicionFallidaError,
    RolNoAutorizadoError,
)


class TestDestinoFijo:
    async def test_transicion_simple(self, motor, event_store, contenedor_base):
        await motor.ejecutar_comando(
            contenedor_base, EjecutarComando(accion="", datos={}),
            "sistema", ["sistema"],
        )
        r = await motor.ejecutar_comando(
            contenedor_base, EjecutarComando(accion="completar", datos={}),
            "usr", ["ejecutivo_junior"],
        )
        assert r["eventos_generados"] >= 1

        eventos = await event_store.obtener_eventos(contenedor_base)
        estados = [
            e.payload["nuevo_estado"]
            for e in eventos
            if e.event_type == "EstadoCambiado" and "nuevo_estado" in e.payload
        ]
        assert estados[-1]["permiso"] == "enviar_a_revision"


class TestDestinoEleccion:
    async def test_falla_sin_responsable(self, motor, event_store, contenedor_base):
        await motor.ejecutar_comando(
            contenedor_base, EjecutarComando(accion="", datos={}),
            "sistema", ["sistema"],
        )
        with pytest.raises(PrecondicionFallidaError):
            await motor.ejecutar_comando(
                contenedor_base,
                EjecutarComando(accion="solicitar_apoyo", datos={}),
                "usr", ["ejecutivo_junior"],
            )


class TestDestinoParalelo:
    async def test_crea_union_y_estados(self, motor, event_store, contenedor_base):
        await motor.ejecutar_comando(
            contenedor_base, EjecutarComando(accion="", datos={}),
            "sistema", ["sistema"],
        )
        await motor.ejecutar_comando(
            contenedor_base, EjecutarComando(accion="completar", datos={}),
            "usr", ["ejecutivo_junior"],
        )
        await motor.ejecutar_comando(
            contenedor_base, EjecutarComando(accion="enviar", datos={}),
            "usr", ["ejecutivo_junior"],
        )

        eventos = await event_store.obtener_eventos(contenedor_base)
        tipos = [e.event_type for e in eventos]
        assert "EstadoCambiado" in tipos
        assert "UnionPendiente" in tipos

        cambios = [e for e in eventos if e.event_type == "EstadoCambiado" and "union_id" in e.payload]
        assert len(cambios) >= 2

    async def test_union_and_completa(self, motor, event_store, contenedor_base):
        await motor.ejecutar_comando(
            contenedor_base, EjecutarComando(accion="", datos={}),
            "sistema", ["sistema"],
        )
        await motor.ejecutar_comando(
            contenedor_base, EjecutarComando(accion="completar", datos={}),
            "usr", ["ejecutivo_junior"],
        )
        await motor.ejecutar_comando(
            contenedor_base, EjecutarComando(accion="enviar", datos={}),
            "usr", ["ejecutivo_junior"],
        )

        eventos = await event_store.obtener_eventos(contenedor_base)
        union_id = None
        ramas = {}
        for e in eventos:
            if e.event_type == "UnionPendiente":
                union_id = e.payload["union_id"]
                for r in e.payload["ramas"]:
                    ramas[r["estado"]["responsable_rol"]] = r["rama_id"]

        await motor.ejecutar_comando(
            contenedor_base,
            EjecutarComando(
                accion="aprobar", datos={"union_id": union_id, "rama_id": ramas["gerente_comercial"]}
            ),
            "gerente", ["gerente_comercial"],
        )
        await motor.ejecutar_comando(
            contenedor_base,
            EjecutarComando(
                accion="aprobar", datos={"union_id": union_id, "rama_id": ramas["asesor_legal"]}
            ),
            "legal", ["asesor_legal"],
        )

        eventos = await event_store.obtener_eventos(contenedor_base)
        tipos = [e.event_type for e in eventos]
        assert "UnionCompletada" in tipos
        assert tipos[-1] == "EstadoCambiado"


class TestErrores:
    async def test_accion_no_permitida(self, motor, event_store, contenedor_base):
        await motor.ejecutar_comando(
            contenedor_base, EjecutarComando(accion="", datos={}),
            "sistema", ["sistema"],
        )
        with pytest.raises(TransicionNoPermitidaError):
            await motor.ejecutar_comando(
                contenedor_base, EjecutarComando(accion="volar", datos={}),
                "usr", ["ejecutivo_junior"],
            )

    async def test_rol_no_autorizado(self, motor, event_store, contenedor_base):
        await motor.ejecutar_comando(
            contenedor_base, EjecutarComando(accion="", datos={}),
            "sistema", ["sistema"],
        )
        with pytest.raises(TransicionNoPermitidaError):
            await motor.ejecutar_comando(
                contenedor_base, EjecutarComando(accion="completar", datos={}),
                "gerente", ["gerente_comercial"],
            )


class TestRutaVIP:
    async def test_vip_va_a_ejecutivo_senior(self, motor, event_store):
        cid = f"VIP-{_uuid.uuid4().hex[:8]}"
        from app.models.events import EventoBase
        ev = EventoBase(
            event_type="ContenedorCreado",
            aggregate_id=cid, version=1,
            workflow_id="cotizacion_v1", actor_id="sistema",
            payload={
                "metadatos": {"monto_estimado": 100000, "tipo_cliente": "corporativo"},
                "contenido": {"tiene_items_complejos": False},
                "estado_inicial": {"responsable_rol": "sistema", "permiso": "clasificar"},
            },
        )
        await event_store.guardar_eventos([ev])
        await motor.ejecutar_comando(
            cid, EjecutarComando(accion="", datos={}),
            "sistema", ["sistema"],
        )
        estado = await motor.reconstruir_estado(cid)
        assert estado["estado_actual"]["responsable_rol"] == "ejecutivo_senior"
