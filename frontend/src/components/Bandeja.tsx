import { useState, useEffect, useCallback } from "react";
import { getBandeja } from "../services/api";

interface Tarea {
  contenedor_id: string;
  workflow_id: string;
  responsable_rol: string;
  permiso_actual: string;
  datos_relevantes: Record<string, any>;
  fecha_entrada: string;
}

interface Props {
  roles: string[];
  onSelect: (contenedorId: string) => void;
  refreshKey: number;
}

export function Bandeja({ roles, onSelect, refreshKey }: Props) {
  const [tareas, setTareas] = useState<Tarea[]>([]);
  const [loading, setLoading] = useState(true);

  const cargar = useCallback(async () => {
    setLoading(true);
    try {
      const data = await getBandeja(roles);
      setTareas(data.tareas ?? []);
    } catch {
      setTareas([]);
    } finally {
      setLoading(false);
    }
  }, [roles]);

  useEffect(() => {
    cargar();
  }, [cargar, refreshKey]);

  if (loading) return <div className="bandeja-loading">Cargando...</div>;

  if (tareas.length === 0)
    return <div className="bandeja-empty">No hay tareas pendientes.</div>;

  return (
    <div className="bandeja">
      <h2>Bandeja de Tareas</h2>
      <table>
        <thead>
          <tr>
            <th>Contenedor</th>
            <th>Rol</th>
            <th>Permiso</th>
            <th>Cliente</th>
            <th>Monto</th>
            <th>Acción</th>
          </tr>
        </thead>
        <tbody>
          {tareas.map((t) => (
            <tr key={`${t.contenedor_id}-${t.permiso_actual}`}>
              <td>{t.contenedor_id}</td>
              <td>{t.responsable_rol}</td>
              <td>{t.permiso_actual}</td>
              <td>{t.datos_relevantes?.cliente_nombre || "-"}</td>
              <td>{t.datos_relevantes?.monto_estimado || "-"}</td>
              <td>
                <button onClick={() => onSelect(t.contenedor_id)}>
                  Abrir
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
