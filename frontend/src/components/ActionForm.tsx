import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { AccionDisponible, CampoRequerido, Evento } from '../types';
import { v4 as uuidv4 } from 'uuid';
import { Play, Check, AlertCircle } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

interface ActionFormProps {
  contenedorId: string;
  onSuccess: () => void;
  eventos: Evento[];
  estadoActual: any;
}

export default function ActionForm({ contenedorId, onSuccess, eventos, estadoActual }: ActionFormProps) {
  const { user } = useAuth();
  const [acciones, setAcciones] = useState<AccionDisponible[]>([]);
  const [accionSel, setAccionSel] = useState('');
  const [datos, setDatos] = useState<Record<string, any>>({});
  const [loading, setLoading] = useState(false);
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState('');
  const [feedback, setFeedback] = useState('');

  const loadActions = async () => {
    setFetching(true);
    setError('');
    try {
      const data = await api.getAccionesDisponibles(contenedorId);
      setAcciones(data || []);
    } catch (err: any) {
      setError('Error al obtener acciones disponibles.');
    } finally {
      setFetching(false);
    }
  };

  useEffect(() => {
    loadActions();
  }, [contenedorId]);

  const selectedAction = acciones.find((a) => a.accion === accionSel);

  // Automatically find the active parallel branch (if any) for the user's role
  const latestUnion = [...eventos].reverse().find(ev => ev.event_type === 'UnionPendiente');
  let activeBranchInfo: { union_id: string; rama_id: string } | null = null;

  if (latestUnion && latestUnion.payload && Array.isArray(latestUnion.payload.ramas)) {
    const userRoles = user?.roles || [];
    const pendingBranch = latestUnion.payload.ramas.find((r: any) => {
      const isRoleMatch = userRoles.includes(r.estado?.responsable_rol);
      const isCompleted = eventos.some(ev => 
        ev.event_type === 'RamaCompletada' && 
        ev.payload?.rama_id === r.rama_id
      );
      return isRoleMatch && !isCompleted;
    });

    if (pendingBranch) {
      activeBranchInfo = {
        union_id: latestUnion.payload.union_id,
        rama_id: pendingBranch.rama_id
      };
    }
  }

  const handleInputChange = (nombre: string, val: any) => {
    setDatos((prev) => ({ ...prev, [nombre]: val }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!accionSel) return;

    setLoading(true);
    setError('');
    setFeedback('');

    const idempotencyKey = uuidv4();

    // Prepare payload merging dynamic fields with branch tracking keys (if in parallel execution)
    const commandData = { ...datos };
    if (activeBranchInfo) {
      commandData.union_id = activeBranchInfo.union_id;
      commandData.rama_id = activeBranchInfo.rama_id;
    }

    try {
      await api.ejecutarComando(contenedorId, {
        accion: accionSel,
        datos: commandData,
        idempotency_key: idempotencyKey,
      });

      setFeedback('Acción ejecutada con éxito');
      setAccionSel('');
      setDatos({});
      
      setTimeout(() => {
        onSuccess();
        loadActions();
      }, 1000);

    } catch (err: any) {
      setError(err.message || 'Error al ejecutar la acción');
    } finally {
      setLoading(false);
    }
  };

  const getResponsableOptions = (rol: string) => {
    switch (rol) {
      case 'ingeniero_tecnico':
        return [{ value: 'ingeniero', label: 'ingeniero (Ingeniero Técnico)' }];
      case 'ejecutivo_junior':
      case 'ejecutivo_senior':
        return [
          { value: 'ejecutivo', label: 'ejecutivo (Ejecutivo Junior)' },
          { value: 'senior', label: 'senior (Ejecutivo Senior)' }
        ];
      case 'gerente_comercial':
        return [{ value: 'gerente', label: 'gerente (Gerente Comercial)' }];
      case 'asesor_legal':
        return [{ value: 'legal', label: 'legal (Asesor Legal)' }];
      default:
        return [{ value: rol, label: rol }];
    }
  };

  if (fetching) {
    return <div className="actions-loading">Cargando acciones disponibles...</div>;
  }

  if (acciones.length === 0) {
    return (
      <div className="empty-actions glass-panel">
        <AlertCircle size={20} className="info-icon" />
        <p>No hay acciones disponibles para tu rol en el estado actual del contenedor.</p>
      </div>
    );
  }

  return (
    <div className="action-form-container glass-panel">
      <h3>Acciones Disponibles</h3>
      {error && <div className="error-banner">{error}</div>}
      {feedback && <div className="success-banner"><Check size={16} /> {feedback}</div>}

      <form onSubmit={handleSubmit} className="action-form">
        <div className="form-group">
          <label htmlFor="action-select">Seleccione una Acción</label>
          <select
            id="action-select"
            value={accionSel}
            onChange={(e) => {
              setAccionSel(e.target.value);
              setDatos({});
              setError('');
            }}
            disabled={loading}
            required
          >
            <option value="">-- Elija una opción --</option>
            {acciones.map((a) => (
              <option key={a.accion} value={a.accion}>
                {a.accion.replace(/_/g, ' ').toUpperCase()}
              </option>
            ))}
          </select>
        </div>

        {selectedAction && selectedAction.datos_requeridos && selectedAction.datos_requeridos.length > 0 && (
          <div className="dynamic-fields">
            <h4>Campos Requeridos</h4>
            {selectedAction.datos_requeridos.map((campo: CampoRequerido) => (
              <div key={campo.nombre} className="form-group">
                <label htmlFor={campo.nombre}>
                  {campo.etiqueta || campo.nombre.replace(/_/g, ' ')}
                  {campo.requerido !== false && <span className="req">*</span>}
                </label>
                {campo.tipo === 'number' ? (
                  <input
                    id={campo.nombre}
                    type="number"
                    value={datos[campo.nombre] ?? ''}
                    onChange={(e) => handleInputChange(campo.nombre, e.target.value ? Number(e.target.value) : '')}
                    required={campo.requerido !== false}
                    disabled={loading}
                  />
                ) : campo.tipo === 'boolean' ? (
                  <input
                    id={campo.nombre}
                    type="checkbox"
                    checked={!!datos[campo.nombre]}
                    onChange={(e) => handleInputChange(campo.nombre, e.target.checked)}
                    disabled={loading}
                    className="checkbox-input"
                  />
                ) : (
                  <input
                    id={campo.nombre}
                    type="text"
                    value={datos[campo.nombre] ?? ''}
                    onChange={(e) => handleInputChange(campo.nombre, e.target.value)}
                    required={campo.requerido !== false}
                    disabled={loading}
                  />
                )}
              </div>
            ))}
          </div>
        )}

        {selectedAction && (selectedAction as any).requiere_eleccion && (
          <div className="dynamic-fields">
            <div className="form-group">
              <label htmlFor="responsable_elegido_id">
                Seleccionar Responsable ({(selectedAction as any).dominio_direccionamiento?.rol || 'Rol'}) <span className="req">*</span>
              </label>
              <select
                id="responsable_elegido_id"
                value={datos.responsable_elegido_id ?? ''}
                onChange={(e) => handleInputChange('responsable_elegido_id', e.target.value)}
                required
                disabled={loading}
              >
                <option value="">-- Seleccione un usuario --</option>
                {getResponsableOptions((selectedAction as any).dominio_direccionamiento?.rol || '').map(opt => (
                  <option key={opt.value} value={opt.value}>{opt.label}</option>
                ))}
              </select>
            </div>
          </div>
        )}

        <button 
          type="submit" 
          disabled={!accionSel || loading} 
          className="btn-primary btn-submit"
        >
          <Play size={16} />
          <span>{loading ? 'Procesando...' : 'Ejecutar Transición'}</span>
        </button>
      </form>
    </div>
  );
}
