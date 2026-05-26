import { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { api } from '../services/api';
import { Contenedor, Evento } from '../types';
import ActionForm from '../components/ActionForm';
import { ArrowLeft, Clock, Info, Shield, Layers, HelpCircle, ChevronRight } from 'lucide-react';

export default function DetalleContenedor() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [contenedor, setContenedor] = useState<Contenedor | null>(null);
  const [eventos, setEventos] = useState<Evento[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadData = useCallback(async () => {
    if (!id) return;
    setLoading(true);
    setError('');
    try {
      const [containerData, eventsData] = await Promise.all([
        api.getContenedor(id),
        api.getEventosContenedor(id).catch(() => ({ eventos: [] })), // Gracefully fall back if events endpoint has issues
      ]);
      setContenedor(containerData);
      setEventos(eventsData.eventos || []);
    } catch (err: any) {
      setError(err.message || 'Error al obtener los detalles del contenedor.');
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  // Helper to translate event types to human readable natural language
  const getEventText = (ev: Evento) => {
    switch (ev.event_type) {
      case 'ContenedorCreado':
        return `Contenedor creado e inicializado con flujo ${ev.workflow_id} (v${ev.payload?.estado_inicial?.version || '1.0'}).`;
      case 'EstadoCambiado': {
        const estado = ev.payload?.nuevo_estado || {};
        const transicion = ev.payload?.transicion_id ? ` mediante la acción "${ev.payload.transicion_id.replace(/T\d[a-z]?_/, '').replace(/_/g, ' ')}"` : ' de forma automática';
        return `Tránsito a permiso "${estado.permiso}" asignado al rol "${estado.responsable_rol}"${transicion}.`;
      }
      case 'UnionPendiente':
        return `Bifurcación paralela activada. Esperando cumplimiento de regla "${ev.payload?.meta_regla || 'AND'}".`;
      case 'RamaCompletada':
        return `Rama completada.`;
      case 'UnionCompletada':
        return `Convergencia de flujo completada con éxito. Continuación del proceso unificado.`;
      default:
        return `${ev.event_type} - Operación procesada en el motor de estados.`;
    }
  };

  if (loading) {
    return (
      <div className="spinner-container">
        <div className="spinner"></div>
        <p>Cargando detalles del contenedor...</p>
      </div>
    );
  }

  if (error || !contenedor) {
    return (
      <div className="detalle-error-page">
        <div className="error-banner">{error || 'No se pudo cargar el contenedor.'}</div>
        <button onClick={() => navigate('/')} className="btn-secondary mt-4">
          <ArrowLeft size={16} />
          <span>Volver a la bandeja</span>
        </button>
      </div>
    );
  }

  const { estado_actual, metadatos, contenido, workflow_id, version } = contenedor as any;

  // Detect if the container was returned by examining the latest state change transition
  const esDevuelto = eventos
    .slice()
    .reverse()
    .find((e) => e.event_type === 'EstadoCambiado')
    ?.payload?.transicion_id?.toLowerCase()
    .includes('devolver') || false;

  return (
    <div className="detalle-page">
      {/* Back button */}
      <button onClick={() => navigate('/')} className="btn-back">
        <ArrowLeft size={18} />
        <span>Volver a la Bandeja</span>
      </button>

      {esDevuelto && (
        <div className="glass-panel" style={{
          marginBottom: '24px',
          padding: '16px 24px',
          border: '1px solid rgba(239, 68, 68, 0.4)',
          background: 'rgba(239, 68, 68, 0.06)',
          borderRadius: '12px',
          display: 'flex',
          alignItems: 'center',
          gap: '16px',
          boxShadow: '0 8px 32px 0 rgba(239, 68, 68, 0.05)',
          backdropFilter: 'blur(4px)'
        }}>
          <Info size={24} style={{ color: '#f87171', flexShrink: 0 }} />
          <div>
            <h4 style={{ margin: 0, color: '#f87171', fontWeight: 600, fontSize: '16px' }}>
              Atención: Cotización Devuelta por Soporte Técnico
            </h4>
            <p style={{ margin: '4px 0 0 0', color: 'rgba(255, 255, 255, 0.75)', fontSize: '14px', lineHeight: '1.5' }}>
              Esta cotización ha sido devuelta por el Ingeniero Técnico. Por favor, revise el historial de trazabilidad y eventos a la derecha para ver los comentarios, realice las correcciones requeridas en el contenido, y vuelva a completarla.
            </p>
          </div>
        </div>
      )}

      <div className="detalle-grid">
        {/* Left Side: Container State & Info */}
        <div className="detalle-main">
          {/* Header info */}
          <div className="contenedor-header-card glass-panel">
            <div className="header-top">
              <span className="badge badge-workflow">
                <Layers size={14} />
                {workflow_id} (v{version})
              </span>
              <span className="version-tag">Secuencia #{version}</span>
            </div>
            <h2>ID: {id}</h2>

            <div className="state-indicator">
              <div className="state-label">Estado Actual</div>
              <div className="state-value">
                <Shield size={20} className="shield-icon" />
                <span>[{estado_actual?.responsable_rol} : {estado_actual?.permiso}]</span>
              </div>
            </div>
          </div>

          {/* Metadata & Content */}
          <div className="metadata-card glass-panel">
            <h3>Datos de la Ficha</h3>
            
            {metadatos && Object.keys(metadatos).length > 0 && (
              <div className="data-section">
                <h4>Metadatos (Control)</h4>
                <div className="data-grid">
                  {Object.entries(metadatos).map(([k, v]) => (
                    <div key={k} className="data-item">
                      <span className="data-key">{k.replace(/_/g, ' ')}</span>
                      <span className="data-val">{String(v)}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {contenido && Object.keys(contenido).length > 0 && (
              <div className="data-section mt-4">
                <h4>Contenido del Documento</h4>
                <div className="data-grid">
                  {Object.entries(contenido).map(([k, v]) => (
                    <div key={k} className="data-item">
                      <span className="data-key">{k.replace(/_/g, ' ')}</span>
                      <span className="data-val">
                        {typeof v === 'object' ? JSON.stringify(v, null, 2) : String(v)}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Action Form */}
          {id && (
            <ActionForm 
              contenedorId={id} 
              onSuccess={loadData} 
              eventos={eventos} 
              estadoActual={estado_actual}
            />
          )}
        </div>

        {/* Right Side: Traceability Timeline */}
        <div className="detalle-sidebar">
          <div className="timeline-card glass-panel">
            <div className="timeline-header">
              <Clock size={20} />
              <h3>Trazabilidad e Historial</h3>
            </div>

            {eventos.length === 0 ? (
              <div className="timeline-empty">
                <Info size={16} />
                <p>No hay eventos de trazabilidad disponibles.</p>
              </div>
            ) : (
              <div className="timeline-container">
                {eventos.map((ev, index) => (
                  <div key={ev.event_id} className="timeline-item">
                    <div className="timeline-badge-wrapper">
                      <div className={`timeline-badge ${ev.event_type}`}>
                        {index + 1}
                      </div>
                      {index < eventos.length - 1 && <div className="timeline-line"></div>}
                    </div>
                    <div className="timeline-content">
                      <div className="timeline-meta">
                        <span className="actor">{ev.actor_id}</span>
                        <span className="time">
                          {new Date(ev.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                        </span>
                      </div>
                      <p className="timeline-text">{getEventText(ev)}</p>
                      {ev.correlation_id && (
                        <span className="correlation-id">
                          CID: {ev.correlation_id.substring(0, 8)}...
                        </span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
