import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../services/api';
import { BandejaItem } from '../types';
import { Eye, RefreshCw, Calendar, DollarSign, User, Plus, X } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function Bandeja() {
  const { user } = useAuth();
  const [tareas, setTareas] = useState<BandejaItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const navigate = useNavigate();

  // Create Modal State
  const [showModal, setShowModal] = useState(false);
  const [clienteNombre, setClienteNombre] = useState('Corporación Alfa');
  const [montoEstimado, setMontoEstimado] = useState(45000);
  const [tipoCliente, setTipoCliente] = useState('regular');
  const [tieneItemsComplejos, setTieneItemsComplejos] = useState(true);
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState('');

  const loadBandeja = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await api.getBandeja();
      setTareas(data.tareas || []);
    } catch (err: any) {
      setError(err.message || 'Error al cargar la bandeja de tareas.');
    } finally {
      setLoading(false);
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreating(true);
    setCreateError('');
    try {
      await api.crearContenedor(
        'cotizacion_v1',
        {
          cliente_nombre: clienteNombre,
          monto_estimado: Number(montoEstimado),
          tipo_cliente: tipoCliente
        },
        {
          tiene_items_complejos: tieneItemsComplejos
        }
      );
      
      setShowModal(false);
      // Reset form
      setClienteNombre('Corporación Alfa');
      setMontoEstimado(45000);
      setTipoCliente('regular');
      setTieneItemsComplejos(true);
      
      // Reload bandeja
      loadBandeja();
    } catch (err: any) {
      setCreateError(err.message || 'Error al crear la cotización');
    } finally {
      setCreating(false);
    }
  };

  useEffect(() => {
    loadBandeja();
  }, []);

  return (
    <div className="bandeja-page">
      <div className="page-header">
        <div>
          <h2>Bandeja de Entrada</h2>
          <p className="subtitle">Gestione y procese los flujos documentales pendientes</p>
        </div>
        <div style={{ display: 'flex', gap: '12px' }}>
          <button 
            onClick={() => setShowModal(true)} 
            className="btn-primary"
            title="Crear nueva cotización"
          >
            <Plus size={18} />
            <span>Nueva Cotización</span>
          </button>
          <button onClick={loadBandeja} className="btn-secondary" title="Recargar bandeja">
            <RefreshCw size={18} className={loading ? 'spin' : ''} />
            <span>Actualizar</span>
          </button>
        </div>
      </div>

      {error && <div className="error-banner">{error}</div>}

      {loading ? (
        <div className="spinner-container">
          <div className="spinner"></div>
          <p>Cargando tareas...</p>
        </div>
      ) : tareas.length === 0 ? (
        <div className="empty-state glass-panel">
          <p>No tienes tareas pendientes asignadas en este momento.</p>
        </div>
      ) : (
        <div className="table-container glass-panel">
          <table className="custom-table">
            <thead>
              <tr>
                <th>Contenedor ID</th>
                <th>Permiso Requerido</th>
                <th>Cliente</th>
                <th>Monto Estimado</th>
                <th>Fecha Entrada</th>
                <th>Acción</th>
              </tr>
            </thead>
            <tbody>
              {tareas.map((t) => (
                <tr 
                  key={`${t.contenedor_id}-${t.permiso_actual}`}
                  style={t.datos_relevantes?.devuelto ? {
                    background: 'rgba(239, 68, 68, 0.04)'
                  } : {}}
                >
                  <td className="id-col" style={t.datos_relevantes?.devuelto ? { borderLeft: '4px solid #ef4444' } : {}}>{t.contenedor_id}</td>
                  <td>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <span className="badge badge-permiso">
                        {t.permiso_actual}
                      </span>
                      {t.datos_relevantes?.devuelto && (
                        <span className="badge badge-devuelto" style={{
                          background: 'rgba(239, 68, 68, 0.15)',
                          color: '#f87171',
                          border: '1px solid rgba(239, 68, 68, 0.3)',
                          fontSize: '11px',
                          padding: '2px 8px',
                          borderRadius: '4px',
                          fontWeight: '600',
                          textTransform: 'uppercase',
                          letterSpacing: '0.05em'
                        }}>
                          Devuelto
                        </span>
                      )}
                    </div>
                  </td>
                  <td className="text-highlight">
                    <User size={14} className="table-icon" />
                    {t.datos_relevantes?.cliente_nombre || 'N/D'}
                  </td>
                  <td className="amount-col">
                    {t.datos_relevantes?.monto_estimado ? (
                      <>
                        <DollarSign size={14} className="table-icon money" />
                        {Number(t.datos_relevantes.monto_estimado).toLocaleString()}
                      </>
                    ) : (
                      '-'
                    )}
                  </td>
                  <td>
                    <span className="date-field">
                      <Calendar size={14} className="table-icon" />
                      {new Date(t.fecha_entrada).toLocaleDateString()}
                    </span>
                  </td>
                  <td>
                    <button 
                      onClick={() => navigate(`/contenedores/${t.contenedor_id}`)}
                      className="btn-action"
                    >
                      <Eye size={16} />
                      <span>Ver Detalles</span>
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Modal Overlay */}
      {showModal && (
        <div className="modal-overlay">
          <div className="modal-card glass-panel">
            <div className="modal-header">
              <h3>Nueva Cotización de Venta</h3>
              <button onClick={() => setShowModal(false)} className="btn-close" title="Cerrar">
                <X size={20} />
              </button>
            </div>

            {createError && <div className="error-banner" style={{ marginBottom: '16px' }}>{createError}</div>}

            <form onSubmit={handleCreate}>
              <div className="form-group">
                <label htmlFor="modal-cliente">Nombre del Cliente</label>
                <input
                  id="modal-cliente"
                  type="text"
                  value={clienteNombre}
                  onChange={(e) => setClienteNombre(e.target.value)}
                  required
                  disabled={creating}
                  placeholder="Ej: Corporación Alfa"
                />
              </div>

              <div className="form-group">
                <label htmlFor="modal-monto">Monto Estimado ($)</label>
                <input
                  id="modal-monto"
                  type="number"
                  value={montoEstimado}
                  onChange={(e) => setMontoEstimado(Number(e.target.value))}
                  required
                  disabled={creating}
                  min="0"
                />
              </div>

              <div className="form-group">
                <label htmlFor="modal-tipo">Tipo de Cliente</label>
                <select
                  id="modal-tipo"
                  value={tipoCliente}
                  onChange={(e) => setTipoCliente(e.target.value)}
                  required
                  disabled={creating}
                >
                  <option value="regular">Regular (Normal)</option>
                  <option value="corporativo">Corporativo (VIP - Ejec. Senior)</option>
                </select>
              </div>

              <div className="form-group checkbox-group">
                <input
                  id="modal-items"
                  type="checkbox"
                  checked={tieneItemsComplejos}
                  onChange={(e) => setTieneItemsComplejos(e.target.checked)}
                  disabled={creating}
                />
                <label htmlFor="modal-items">
                  ¿Tiene ítems complejos? (Habilita el bucle de Soporte Técnico)
                </label>
              </div>

              <div className="modal-footer">
                <button 
                  type="button" 
                  onClick={() => setShowModal(false)} 
                  className="btn-secondary"
                  disabled={creating}
                >
                  Cancelar
                </button>
                <button 
                  type="submit" 
                  className="btn-primary"
                  disabled={creating}
                >
                  {creating ? 'Creando...' : 'Crear Cotización'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      <style>{`
        .modal-overlay {
          position: fixed;
          top: 0;
          left: 0;
          right: 0;
          bottom: 0;
          background: rgba(3, 2, 10, 0.85);
          backdrop-filter: blur(8px);
          display: flex;
          align-items: center;
          justify-content: center;
          z-index: 1000;
          animation: fadeIn 0.2s ease;
          padding: 16px;
        }
        .modal-card {
          width: 100%;
          max-width: 500px;
          padding: 32px;
          position: relative;
          border: 1px solid rgba(99, 102, 241, 0.3) !important;
          animation: scaleIn 0.2s cubic-bezier(0.34, 1.56, 0.64, 1);
          box-shadow: 0 20px 40px rgba(0, 0, 0, 0.5) !important;
        }
        .modal-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 24px;
        }
        .modal-header h3 {
          margin: 0;
          font-size: 20px;
          color: #fff;
        }
        .btn-close {
          background: none;
          border: none;
          color: var(--text-secondary);
          cursor: pointer;
          padding: 4px;
          display: flex;
          align-items: center;
          justify-content: center;
          border-radius: 50%;
          transition: all 0.2s;
        }
        .btn-close:hover {
          background: rgba(255, 255, 255, 0.05);
          color: #fff;
        }
        .modal-footer {
          display: flex;
          justify-content: flex-end;
          gap: 12px;
          margin-top: 24px;
        }
        .checkbox-group {
          flex-direction: row !important;
          align-items: center;
          gap: 12px;
          cursor: pointer;
          margin-top: 8px;
        }
        .checkbox-group input {
          width: 18px;
          height: 18px;
          cursor: pointer;
          accent-color: var(--primary);
        }
        .checkbox-group label {
          cursor: pointer;
          user-select: none;
        }
        @keyframes fadeIn {
          from { opacity: 0; }
          to { opacity: 1; }
        }
        @keyframes scaleIn {
          from { transform: scale(0.96); opacity: 0; }
          to { transform: scale(1); opacity: 1; }
        }
      `}</style>
    </div>
  );
}
