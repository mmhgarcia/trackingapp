import { AccionDisponible, BandejaItem, ComandoRequest, Contenedor, LoginResponse } from './types';

// Utility event to trigger logout on 401
export const EVENT_UNAUTHORIZED = 'api:unauthorized';

function getToken(): string | null {
  return localStorage.getItem('access_token');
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

  const response = await fetch(url, { ...options, headers });
  
  if (response.status === 401) {
    // Dispatch event so AuthContext can logout user
    window.dispatchEvent(new Event(EVENT_UNAUTHORIZED));
    throw new Error('No autorizado');
  }
  
  if (!response.ok) {
    let errorMessage = 'Error en la petición';
    try {
      const errorData = await response.json();
      errorMessage = errorData.detail || errorData.message || errorMessage;
    } catch (e) {
      // Ignorar error al parsear JSON
    }
    throw new Error(errorMessage);
  }
  
  return response;
}

export const api = {
  async login(username: string, password: string):Promise<LoginResponse> {
    const formData = new URLSearchParams();
    formData.append('username', username);
    formData.append('password', password);
    
    // As per phase 3, login might be using OAuth2PasswordRequestForm
    const response = await fetch('/api/login', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded'
      },
      body: formData.toString()
    });
    
    if (!response.ok) {
      throw new Error('Credenciales inválidas');
    }
    
    return response.json();
  },

  async getBandeja(): Promise<BandejaItem[]> {
    const response = await fetchWithAuth('/api/bandeja');
    return response.json();
  },

  async getContenedor(id: string): Promise<Contenedor> {
    const response = await fetchWithAuth(`/api/contenedores/${id}`);
    return response.json();
  },

  async getAccionesDisponibles(contenedorId: string): Promise<AccionDisponible[]> {
    const response = await fetchWithAuth(`/api/contenedores/${contenedorId}/acciones-disponibles`);
    return response.json();
  },

  async ejecutarComando(contenedorId: string, comando: ComandoRequest): Promise<any> {
    const response = await fetchWithAuth(`/api/contenedores/${contenedorId}/comandos`, {
      method: 'POST',
      body: JSON.stringify(comando)
    });
    return response.json();
  }
};
