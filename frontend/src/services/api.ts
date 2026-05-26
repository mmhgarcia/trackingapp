import { AccionDisponible, BandejaItem, ComandoRequest, Contenedor, LoginResponse, Evento } from '../types';

const API_BASE = import.meta.env.VITE_API_URL || "/api";

// Utility event to trigger logout on 401
export const EVENT_UNAUTHORIZED = 'api:unauthorized';

function getTabId(): string {
  const hash = window.location.hash;
  if (hash.startsWith('#tab=')) return hash.slice(5);
  return '';
}

function getToken(): string | null {
  const tabId = getTabId();
  if (!tabId) return null;
  try {
    return sessionStorage.getItem(`auth_${tabId}_access_token`);
  } catch {
    return null;
  }
}

async function fetchWithAuth(url: string, options: RequestInit = {}) {
  const token = getToken();
  const headers = new Headers(options.headers || {});
  
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }
  if (!headers.has('Content-Type') && !(options.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json');
  }

  const response = await fetch(`${API_BASE}${url}`, { ...options, headers });
  
  if (response.status === 401) {
    window.dispatchEvent(new Event(EVENT_UNAUTHORIZED));
    throw new Error('No autorizado');
  }
  
  if (!response.ok) {
    let errorMessage = 'Error en la petición';
    try {
      const errorData = await response.json();
      errorMessage = errorData.detail || errorData.message || errorMessage;
    } catch (e) {
      // Ignore
    }
    throw new Error(errorMessage);
  }
  
  return response;
}

export const api = {
  async login(username: string, password: string): Promise<LoginResponse> {
    const formData = new URLSearchParams();
    formData.append('username', username);
    formData.append('password', password);
    
    const response = await fetch(`${API_BASE}/login`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded'
      },
      body: formData.toString()
    });
    
    if (!response.ok) {
      let errorMessage = 'Credenciales inválidas';
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorData.message || errorMessage;
      } catch (e) {}
      throw new Error(errorMessage);
    }
    
    return response.json();
  },

  async getBandeja(): Promise<{ tareas: BandejaItem[] }> {
    const response = await fetchWithAuth('/bandeja');
    return response.json();
  },

  async getContenedor(id: string): Promise<Contenedor> {
    const response = await fetchWithAuth(`/contenedores/${id}`);
    return response.json();
  },

  async getAccionesDisponibles(contenedorId: string): Promise<AccionDisponible[]> {
    const response = await fetchWithAuth(`/contenedores/${contenedorId}/acciones-disponibles`);
    const data = await response.json();
    return data.acciones_disponibles || [];
  },

  async ejecutarComando(contenedorId: string, comando: ComandoRequest): Promise<any> {
    const response = await fetchWithAuth(`/contenedores/${contenedorId}/comandos`, {
      method: 'POST',
      body: JSON.stringify(comando)
    });
    return response.json();
  },

  async crearContenedor(workflowId: string, metadatos: any, contenido: any = {}): Promise<any> {
    const response = await fetchWithAuth('/contenedores', {
      method: 'POST',
      body: JSON.stringify({ workflow_id: workflowId, metadatos, contenido })
    });
    return response.json();
  },

  async getEventosContenedor(contenedorId: string): Promise<{ eventos: Evento[] }> {
    const response = await fetchWithAuth(`/contenedores/${contenedorId}/eventos`);
    return response.json();
  }
};
