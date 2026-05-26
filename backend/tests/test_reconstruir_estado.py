import pytest
import pytest_asyncio
from app.models.events import EventoBase
from app.models.commands import EjecutarComando


class TestReconstruirEstado:
    async def test_contenedor_nuevo(self, motor, contenedor_base):
        estado = await motor.reconstruir_estado(contenedor_base)
        # Auto-transicion deberia haber corrido T0_clasificar_normal
        assert estado["workflow_id"] == "cotizacion_v1"
        assert estado["estado_actual"] is not None

    async def test_contenedor_tras_automatica(self, motor, event_store, contenedor_base):
        await motor.ejecutar_comando(
            contenedor_base, EjecutarComando(accion="", datos={}),
            "sistema", ["sistema"],
        )
        estado = await motor.reconstruir_estado(contenedor_base)
        assert estado["estado_actual"]["permiso"] == "cotizar"
        assert estado["estado_actual"]["responsable_rol"] in (
            "ejecutivo_junior", "ejecutivo_senior"
        )

    async def test_reconstruye_metadatos(self, motor, contenedor_base):
        estado = await motor.reconstruir_estado(contenedor_base)
        assert estado["metadatos"]["monto_estimado"] == 10000

    async def test_union_pendiente_no_existe(self, motor, contenedor_base):
        estado = await motor.reconstruir_estado(contenedor_base)
        assert estado["uniones_pendientes"] == {}

    async def test_union_pendiente_tras_paralelo(self, motor, event_store, contenedor_base):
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
        estado = await motor.reconstruir_estado(contenedor_base)
        assert len(estado["uniones_pendientes"]) == 1
        uid = list(estado["uniones_pendientes"].keys())[0]
        assert estado["uniones_pendientes"][uid]["meta"] == "AND"

    async def test_ramas_activas_tras_paralelo(self, motor, event_store, contenedor_base):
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
        estado = await motor.reconstruir_estado(contenedor_base)
        assert len(estado["ramas_activas"]) == 2

    async def test_interleaving_union(self, motor, event_store, contenedor_base):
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
        rama_g = rama_l = None
        for e in eventos:
            if e.event_type == "UnionPendiente":
                union_id = e.payload["union_id"]
                for r in e.payload["ramas"]:
                    if r["estado"]["responsable_rol"] == "gerente_comercial":
                        rama_g = r["rama_id"]
                    else:
                        rama_l = r["rama_id"]

        await motor.ejecutar_comando(
            contenedor_base,
            EjecutarComando(
                accion="aprobar", datos={"union_id": union_id, "rama_id": rama_g}
            ),
            "gerente", ["gerente_comercial"],
        )
        estado = await motor.reconstruir_estado(contenedor_base)
        assert len(estado["ramas_activas"]) == 1

        await motor.ejecutar_comando(
            contenedor_base,
            EjecutarComando(
                accion="aprobar", datos={"union_id": union_id, "rama_id": rama_l}
            ),
            "legal", ["asesor_legal"],
        )
        estado = await motor.reconstruir_estado(contenedor_base)
        assert estado["ramas_activas"] == []
        assert len(estado["uniones_pendientes"]) == 0 or all(
            uni["ramas_completadas"]
            for uni in estado["uniones_pendientes"].values()
        )
