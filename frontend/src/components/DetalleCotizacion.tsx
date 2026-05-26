import { useState, useEffect, useCallback } from "react";
import { ejecutarComando, getContenedor } from "../services/api";
import { DialogoAccion } from "./DialogoAccion";

interface EstadoInfo {
  responsable_rol: string;
  permiso: string;
  metadatos: Record<string, any>;
  contenido: Record<string, any>;
  workflow_id: string;
  version: number;
}

interface Props {
  contenedorId: string;
  onRefresh: () => void;
}

export function DetalleCotizacion({ contenedorId, onRefresh }: Props) {
  const [estado, setEstado] = useState<EstadoInfo | null>(null);
  const [loading, setLoading] = useState(true);

  const cargarEstado = useCallback(async () => {
    setLoading(true);
    try {
      const res = await getContenedor(contenedorId);
      setEstado({
        responsable_rol: res.estado_actual?.responsable_rol || "desconocido",
        permiso: res.estado_actual?.permiso || "desconocido",
        metadatos: res.metadatos || {},
        contenido: res.contenido || {},
        workflow_id: res.workflow_id || "",
        version: res.version || 0,
      });
    } catch {
      setEstado(null);
    } finally {
      setLoading(false);
    }
  }, [contenedorId]);

  useEffect(() => {
    cargarEstado();
  }, [cargarEstado]);

  if (loading) return <div className="detalle-loading">Cargando detalle...</div>;
  if (!estado) return <div className="detalle-error">Error al cargar detalle</div>;

  return (
    <div className="detalle">
      <h2>Detalle: {contenedorId}</h2>
      <div className="detalle-info">
        <p>
          <strong>Estado:</strong> [{estado.responsable_rol}, {estado.permiso}]
        </p>
        <p>
          <strong>Workflow:</strong> {estado.workflow_id} (v{estado.version})
        </p>
        {estado.metadatos?.cliente_nombre && (
          <p>
            <strong>Cliente:</strong> {estado.metadatos.cliente_nombre}
          </p>
        )}
        {estado.metadatos?.monto_estimado && (
          <p>
            <strong>Monto:</strong> {estado.metadatos.monto_estimado}
          </p>
        )}
      </div>
      <DialogoAccion
        contenedorId={contenedorId}
        permisoActual={estado.permiso}
        responsableRol={estado.responsable_rol}
        onAction={async (accion, datos) => {
          await ejecutarComando(contenedorId, accion, datos);
          cargarEstado();
          onRefresh();
        }}
      />
    </div>
  );
}
