export interface LoginResponse {
  access_token: string;
  token_type: string;
}

export interface User {
  id: string;
  username: string;
  roles: string[];
}

export interface BandejaItem {
  contenedor_id: string;
  workflow_id: string;
  responsable_rol?: string;
  responsable_usuario_id?: string;
  permiso_actual: string;
  datos_relevantes: Record<string, any>;
  fecha_entrada: string;
  sla_limite?: string;
  estado_union_id?: string;
}

export interface ContenedorState {
  estado_actual: string;
  metadatos: Record<string, any>;
  contenido: Record<string, any>;
  uniones_pendientes: Record<string, any>;
}

export interface Contenedor {
  id: string;
  estado: ContenedorState;
  // TODO: Add any other fields returned by the real backend
}

export interface CampoRequerido {
  nombre: string;
  tipo: string;
  etiqueta?: string;
  requerido?: boolean;
}

export interface AccionDisponible {
  accion: string;
  datos_requeridos: CampoRequerido[];
  requiere_responsable?: boolean;
}

export interface ComandoRequest {
  accion: string;
  datos: Record<string, any>;
  idempotency_key?: string;
}

export interface Evento {
  event_id: string;
  event_type: string;
  aggregate_id: string;
  version: number;
  payload: Record<string, any>;
  timestamp: string;
  actor_id: string;
  workflow_id: string;
  correlation_id?: string;
  metadata?: Record<string, any>;
}

