from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
import json

revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "workflows",
        sa.Column("workflow_id", sa.String(100), nullable=False),
        sa.Column("version", sa.String(20), nullable=False),
        sa.Column("definicion", postgresql.JSONB(), nullable=False),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default="true"),
        sa.PrimaryKeyConstraint("workflow_id", "version"),
    )

    from sqlalchemy import literal

    op.execute(
        sa.text(
            """
        INSERT INTO workflows (workflow_id, version, definicion, activo)
        VALUES ('cotizacion_v1', '1.0', CAST(:definicion AS jsonb), true)
        """
        ).bindparams(
            definicion=json.dumps(_definicion_cotizacion()),
        )
    )


def downgrade() -> None:
    op.drop_table("workflows")


def _definicion_cotizacion():
    return {
        "workflow_id": "cotizacion_v1",
        "version": "1.0",
        "roles": [
            "sistema",
            "cliente",
            "ejecutivo_junior",
            "ejecutivo_senior",
            "ingeniero_tecnico",
            "gerente_comercial",
            "asesor_legal",
        ],
        "estado_inicial": {
            "responsable_rol": "sistema",
            "permiso": "clasificar",
        },
        "transiciones": [
            {
                "id": "T0_clasificar_vip",
                "origen": {"responsable_rol": "sistema", "permiso": "clasificar"},
                "disparador": {"tipo": "automatico"},
                "precondiciones": [
                    {
                        "tipo": "regla",
                        "expresion": "metadatos.monto_estimado > 50000 or metadatos.tipo_cliente == 'corporativo'",
                    }
                ],
                "destino": {
                    "tipo": "fijo",
                    "nuevo_estado": {
                        "responsable_rol": "ejecutivo_senior",
                        "permiso": "cotizar",
                    },
                },
            },
            {
                "id": "T0_clasificar_normal",
                "origen": {"responsable_rol": "sistema", "permiso": "clasificar"},
                "disparador": {"tipo": "automatico"},
                "precondiciones": [
                    {
                        "tipo": "regla",
                        "expresion": "metadatos.monto_estimado <= 50000 and metadatos.tipo_cliente != 'corporativo'",
                    }
                ],
                "destino": {
                    "tipo": "fijo",
                    "nuevo_estado": {
                        "responsable_rol": "ejecutivo_junior",
                        "permiso": "cotizar",
                    },
                },
            },
            {
                "id": "T1a_solicitar_apoyo",
                "origen": {"responsable_rol": "ejecutivo_junior", "permiso": "cotizar"},
                "disparador": {"tipo": "manual", "accion": "solicitar_apoyo"},
                "precondiciones": [
                    {
                        "tipo": "regla",
                        "expresion": "contenido.tiene_items_complejos == true",
                        "mensaje_error": "Esta cotizacion no tiene items complejos",
                    }
                ],
                "destino": {
                    "tipo": "eleccion_usuario",
                    "dominio_direccionamiento": {"rol": "ingeniero_tecnico"},
                    "nuevo_permiso": "cotizar_item",
                },
            },
            {
                "id": "T1b_completar_cotizacion",
                "origen": {"responsable_rol": "ejecutivo_junior", "permiso": "cotizar"},
                "disparador": {"tipo": "manual", "accion": "completar"},
                "precondiciones": [],
                "destino": {
                    "tipo": "fijo",
                    "nuevo_estado": {
                        "responsable_rol": "ejecutivo_junior",
                        "permiso": "enviar_a_revision",
                    },
                },
            },
            {
                "id": "T1c_devolver_cotizacion",
                "origen": {"responsable_rol": "ingeniero_tecnico", "permiso": "cotizar_item"},
                "disparador": {"tipo": "manual", "accion": "devolver"},
                "precondiciones": [],
                "destino": {
                    "tipo": "fijo",
                    "nuevo_estado": {
                        "responsable_rol": "ejecutivo_junior",
                        "permiso": "cotizar",
                    },
                },
            },
            {
                "id": "T1d_completar_cotizacion_vip",
                "origen": {"responsable_rol": "ejecutivo_senior", "permiso": "cotizar"},
                "disparador": {"tipo": "manual", "accion": "completar"},
                "precondiciones": [],
                "destino": {
                    "tipo": "fijo",
                    "nuevo_estado": {
                        "responsable_rol": "ejecutivo_senior",
                        "permiso": "enviar_a_revision",
                    },
                },
            },
            {
                "id": "T2a_enviar_revision",
                "origen": {
                    "responsable_rol": "ejecutivo_junior",
                    "permiso": "enviar_a_revision",
                },
                "disparador": {"tipo": "manual", "accion": "enviar"},
                "precondiciones": [],
                "destino": {
                    "tipo": "paralelo",
                    "ramas": [
                        {"responsable_rol": "gerente_comercial", "permiso": "aprobar_margen"},
                        {"responsable_rol": "asesor_legal", "permiso": "aprobar_terminos"},
                    ],
                    "meta_regla_union": "AND",
                    "transicion_union": "T_union_aprobacion",
                },
            },
            {
                "id": "T2b_enviar_revision_vip",
                "origen": {
                    "responsable_rol": "ejecutivo_senior",
                    "permiso": "enviar_a_revision",
                },
                "disparador": {"tipo": "manual", "accion": "enviar"},
                "precondiciones": [],
                "destino": {
                    "tipo": "fijo",
                    "nuevo_estado": {
                        "responsable_rol": "gerente_comercial",
                        "permiso": "aprobar_margen",
                    },
                },
            },
            {
                "id": "T3a_aprobar_margen",
                "origen": {"responsable_rol": "gerente_comercial", "permiso": "aprobar_margen"},
                "disparador": {"tipo": "manual", "accion": "aprobar"},
                "precondiciones": [],
                "destino": {"tipo": "finalizacion_rama"},
            },
            {
                "id": "T3a_rechazar_margen",
                "origen": {"responsable_rol": "gerente_comercial", "permiso": "aprobar_margen"},
                "disparador": {"tipo": "manual", "accion": "rechazar"},
                "precondiciones": [],
                "destino": {
                    "tipo": "fijo",
                    "nuevo_estado": {
                        "responsable_rol": "ejecutivo_junior",
                        "permiso": "cotizar",
                    },
                },
            },
            {
                "id": "T3b_aprobar_terminos",
                "origen": {"responsable_rol": "asesor_legal", "permiso": "aprobar_terminos"},
                "disparador": {"tipo": "manual", "accion": "aprobar"},
                "precondiciones": [],
                "destino": {"tipo": "finalizacion_rama"},
            },
            {
                "id": "T3b_aprobar_con_cambios",
                "origen": {"responsable_rol": "asesor_legal", "permiso": "aprobar_terminos"},
                "disparador": {"tipo": "manual", "accion": "aprobar_con_cambios"},
                "precondiciones": [],
                "destino": {"tipo": "finalizacion_rama"},
            },
            {
                "id": "T3b_rechazar_terminos",
                "origen": {"responsable_rol": "asesor_legal", "permiso": "aprobar_terminos"},
                "disparador": {"tipo": "manual", "accion": "rechazar"},
                "precondiciones": [],
                "destino": {
                    "tipo": "fijo",
                    "nuevo_estado": {
                        "responsable_rol": "ejecutivo_junior",
                        "permiso": "cotizar",
                    },
                },
            },
            {
                "id": "T_union_aprobacion",
                "origen": None,
                "disparador": {
                    "tipo": "union",
                    "transiciones_ramas": ["T3a_aprobar_margen", "T3b_aprobar_terminos"],
                },
                "precondiciones": [],
                "destino": {
                    "tipo": "fijo",
                    "nuevo_estado": {
                        "responsable_rol": "sistema",
                        "permiso": "generar_documento",
                    },
                },
            },
            {
                "id": "T4_generar_documento",
                "origen": {"responsable_rol": "sistema", "permiso": "generar_documento"},
                "disparador": {"tipo": "automatico"},
                "precondiciones": [],
                "destino": {
                    "tipo": "fijo",
                    "nuevo_estado": {
                        "responsable_rol": "cliente",
                        "permiso": "responder",
                    },
                },
            },
            {
                "id": "T5a_aceptar",
                "origen": {"responsable_rol": "cliente", "permiso": "responder"},
                "disparador": {"tipo": "manual", "accion": "aceptar"},
                "precondiciones": [],
                "destino": {
                    "tipo": "fijo",
                    "nuevo_estado": {
                        "responsable_rol": "sistema",
                        "permiso": "cerrado_aceptado",
                    },
                },
            },
            {
                "id": "T5b_rechazar",
                "origen": {"responsable_rol": "cliente", "permiso": "responder"},
                "disparador": {"tipo": "manual", "accion": "rechazar"},
                "precondiciones": [],
                "destino": {
                    "tipo": "fijo",
                    "nuevo_estado": {
                        "responsable_rol": "sistema",
                        "permiso": "cerrado_rechazado",
                    },
                },
            },
            {
                "id": "T5c_solicitar_cambios",
                "origen": {"responsable_rol": "cliente", "permiso": "responder"},
                "disparador": {"tipo": "manual", "accion": "solicitar_cambios"},
                "precondiciones": [],
                "destino": {
                    "tipo": "fijo",
                    "nuevo_estado": {
                        "responsable_rol": "sistema",
                        "permiso": "clasificar",
                    },
                },
            },
        ],
    }
