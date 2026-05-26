import uuid as _uuid
import pytest
from app.models.events import EventoBase
from app.models.commands import EjecutarComando


class TestFlujoNormal:
    async def test_flujo_completo(self, motor, event_store):
        cid = f"INT-NORMAL-{_uuid.uuid4().hex[:8]}"

        ev = EventoBase(
            event_type="ContenedorCreado",
            aggregate_id=cid, version=1,
            workflow_id="cotizacion_v1", actor_id="sistema",
            payload={
                "metadatos": {"monto_estimado": 10000, "tipo_cliente": "pyme"},
                "contenido": {"tiene_items_complejos": False, "items_cotizados": []},
                "estado_inicial": {"responsable_rol": "sistema", "permiso": "clasificar"},
            },
        )
        await event_store.guardar_eventos([ev])

        await motor.ejecutar_comando(
            cid, EjecutarComando(accion="", datos={}), "sistema", ["sistema"],
        )

        await motor.ejecutar_comando(
            cid, EjecutarComando(accion="completar", datos={}),
            "usr", ["ejecutivo_junior"],
        )

        await motor.ejecutar_comando(
            cid, EjecutarComando(accion="enviar", datos={}),
            "usr", ["ejecutivo_junior"],
        )

        eventos = await event_store.obtener_eventos(cid)
        union_id = ramas = None
        for e in eventos:
            if e.event_type == "UnionPendiente":
                union_id = e.payload["union_id"]
                ramas = {r["estado"]["responsable_rol"]: r["rama_id"] for r in e.payload["ramas"]}

        await motor.ejecutar_comando(
            cid, EjecutarComando(accion="aprobar",
                datos={"union_id": union_id, "rama_id": ramas["gerente_comercial"]}),
            "gerente", ["gerente_comercial"],
        )
        await motor.ejecutar_comando(
            cid, EjecutarComando(accion="aprobar",
                datos={"union_id": union_id, "rama_id": ramas["asesor_legal"]}),
            "legal", ["asesor_legal"],
        )

        estado = await motor.reconstruir_estado(cid)
        assert estado["estado_actual"]["permiso"] == "responder"
        assert estado["estado_actual"]["responsable_rol"] == "cliente"

        eventos = await event_store.obtener_eventos(cid)
        assert len(eventos) >= 10


class TestRutaVIP:
    async def test_flujo_vip(self, motor, event_store):
        cid = f"INT-VIP-{_uuid.uuid4().hex[:8]}"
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
            cid, EjecutarComando(accion="", datos={}), "sistema", ["sistema"],
        )
        await motor.ejecutar_comando(
            cid, EjecutarComando(accion="completar", datos={}),
            "usr", ["ejecutivo_senior"],
        )
        await motor.ejecutar_comando(
            cid, EjecutarComando(accion="enviar", datos={}),
            "usr", ["ejecutivo_senior"],
        )
        eventos = await event_store.obtener_eventos(cid)
        union_events = [e for e in eventos if e.event_type == "UnionPendiente"]
        assert len(union_events) == 0


class TestCicloCambios:
    async def test_solicitar_cambios_vuelve_a_clasificar(self, motor, event_store):
        cid = f"INT-CICLO-{_uuid.uuid4().hex[:8]}"
        ev = EventoBase(
            event_type="ContenedorCreado",
            aggregate_id=cid, version=1,
            workflow_id="cotizacion_v1", actor_id="sistema",
            payload={
                "metadatos": {"monto_estimado": 10000, "tipo_cliente": "pyme"},
                "contenido": {"tiene_items_complejos": False},
                "estado_inicial": {"responsable_rol": "sistema", "permiso": "clasificar"},
            },
        )
        await event_store.guardar_eventos([ev])
        await motor.ejecutar_comando(
            cid, EjecutarComando(accion="", datos={}), "sistema", ["sistema"],
        )
        await motor.ejecutar_comando(
            cid, EjecutarComando(accion="completar", datos={}),
            "usr", ["ejecutivo_junior"],
        )
        await motor.ejecutar_comando(
            cid, EjecutarComando(accion="enviar", datos={}),
            "usr", ["ejecutivo_junior"],
        )

        eventos = await event_store.obtener_eventos(cid)
        union_id = ramas = None
        for e in eventos:
            if e.event_type == "UnionPendiente":
                union_id = e.payload["union_id"]
                ramas = {r["estado"]["responsable_rol"]: r["rama_id"] for r in e.payload["ramas"]}

        await motor.ejecutar_comando(
            cid, EjecutarComando(accion="aprobar",
                datos={"union_id": union_id, "rama_id": ramas["gerente_comercial"]}),
            "gerente", ["gerente_comercial"],
        )
        await motor.ejecutar_comando(
            cid, EjecutarComando(accion="aprobar",
                datos={"union_id": union_id, "rama_id": ramas["asesor_legal"]}),
            "legal", ["asesor_legal"],
        )

        estado = await motor.reconstruir_estado(cid)
        assert estado["estado_actual"]["permiso"] == "responder"

        await motor.ejecutar_comando(
            cid, EjecutarComando(accion="solicitar_cambios", datos={}),
            "cliente", ["cliente"],
        )

        estado = await motor.reconstruir_estado(cid)
        # solicitar_cambios va a [sistema, clasificar], pero la auto-transicion T0
        # lo mueve inmediatamente a [ejecutivo_junior, cotizar] (monto < 50k)
        assert estado["estado_actual"]["permiso"] == "cotizar"
        assert estado["estado_actual"]["responsable_rol"] == "ejecutivo_junior"
