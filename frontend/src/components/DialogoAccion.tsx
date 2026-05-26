import { useState } from "react";

interface Props {
  contenedorId: string;
  permisoActual: string;
  responsableRol: string;
  onAction: (accion: string, datos: any) => Promise<void>;
}

type AccionDef = {
  accion: string;
  label: string;
  campos?: { name: string; label: string; type: string }[];
};

const ACCIONES_POR_PERMISO: Record<string, AccionDef[]> = {
  cotizar: [
    { accion: "completar", label: "Completar cotización" },
    {
      accion: "solicitar_apoyo",
      label: "Solicitar apoyo técnico",
      campos: [
        {
          name: "responsable_elegido_id",
          label: "Ingeniero",
          type: "text",
        },
      ],
    },
  ],
  enviar_a_revision: [
    { accion: "enviar", label: "Enviar a revisión" },
  ],
  aprobar_margen: [
    { accion: "aprobar", label: "Aprobar margen" },
    {
      accion: "rechazar",
      label: "Rechazar",
      campos: [{ name: "comentario", label: "Comentario", type: "text" }],
    },
  ],
  aprobar_terminos: [
    { accion: "aprobar", label: "Aprobar términos" },
    {
      accion: "aprobar_con_cambios",
      label: "Aprobar con cambios",
      campos: [
        { name: "cambios", label: "Cambios propuestos", type: "text" },
      ],
    },
    {
      accion: "rechazar",
      label: "Rechazar",
      campos: [{ name: "comentario", label: "Comentario", type: "text" }],
    },
  ],
  generar_documento: [],
  responder: [
    { accion: "aceptar", label: "Aceptar propuesta" },
    { accion: "rechazar", label: "Rechazar propuesta" },
    {
      accion: "solicitar_cambios",
      label: "Solicitar cambios",
      campos: [{ name: "comentario", label: "Comentario", type: "text" }],
    },
  ],
};

export function DialogoAccion({
  permisoActual,
  responsableRol,
  onAction,
}: Props) {
  const [accionSel, setAccionSel] = useState("");
  const [datos, setDatos] = useState<Record<string, any>>({});
  const [ejecutando, setEjecutando] = useState(false);

  const acciones = ACCIONES_POR_PERMISO[permisoActual] || [];
  const accionDef = acciones.find((a) => a.accion === accionSel);

  if (responsableRol === "sistema" || responsableRol === "cliente") {
    return (
      <div className="dialogo-accion">
        <p className="dialogo-info">
          Estado automático o externo. No hay acciones disponibles.
        </p>
      </div>
    );
  }

  if (acciones.length === 0) {
    return (
      <div className="dialogo-accion">
        <p className="dialogo-info">
          No hay acciones disponibles para este estado.
        </p>
      </div>
    );
  }

  const handleSubmit = async () => {
    setEjecutando(true);
    try {
      await onAction(accionSel, datos);
      setAccionSel("");
      setDatos({});
    } finally {
      setEjecutando(false);
    }
  };

  return (
    <div className="dialogo-accion">
      <h3>Acciones</h3>
      <select
        value={accionSel}
        onChange={(e) => {
          setAccionSel(e.target.value);
          setDatos({});
        }}
      >
        <option value="">Seleccionar acción...</option>
        {acciones.map((a) => (
          <option key={a.accion} value={a.accion}>
            {a.label}
          </option>
        ))}
      </select>

      {accionDef?.campos?.map((campo) => (
        <div key={campo.name} className="campo">
          <label>{campo.label}:</label>
          <input
            type={campo.type}
            value={datos[campo.name] || ""}
            onChange={(e) =>
              setDatos((prev) => ({ ...prev, [campo.name]: e.target.value }))
            }
          />
        </div>
      ))}

      <button onClick={handleSubmit} disabled={!accionSel || ejecutando}>
        {ejecutando ? "Ejecutando..." : "Ejecutar"}
      </button>
    </div>
  );
}
