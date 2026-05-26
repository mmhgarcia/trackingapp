import React, { createContext, useContext, useState, useCallback } from 'react';
import { EVENT_UNAUTHORIZED } from '../services/api';
import { User } from '../types';

function getTabId(): string {
  const hash = window.location.hash;
  if (hash.startsWith('#tab=')) {
    return hash.slice(5);
  }
  const newId = crypto.randomUUID();
  window.location.hash = `tab=${newId}`;
  return newId;
}

function storageKey(suffix: string): string {
  return `auth_${getTabId()}_${suffix}`;
}

function getStored(key: string): string | null {
  try {
    return sessionStorage.getItem(storageKey(key));
  } catch {
    return null;
  }
}

function setStored(key: string, value: string) {
  try {
    sessionStorage.setItem(storageKey(key), value);
  } catch {
    // storage full or unavailable
  }
}

function removeStored(key: string) {
  try {
    sessionStorage.removeItem(storageKey(key));
  } catch {
    // ignore
  }
}

interface AuthContextType {
  token: string | null;
  user: User | null;
  login: (token: string, user: User) => void;
  logout: () => void;
  isAuthenticated: boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [token, setToken] = useState<string | null>(() => getStored('access_token'));
  const [user, setUser] = useState<User | null>(() => {
    const savedUser = getStored('user');
    return savedUser ? JSON.parse(savedUser) : null;
  });

  const login = useCallback((newToken: string, newUser: User) => {
    setStored('access_token', newToken);
    setStored('user', JSON.stringify(newUser));
    setToken(newToken);
    setUser(newUser);
  }, []);

  const logout = useCallback(() => {
    removeStored('access_token');
    removeStored('user');
    setToken(null);
    setUser(null);
  }, []);

  React.useEffect(() => {
    const handleUnauthorized = () => logout();
    window.addEventListener(EVENT_UNAUTHORIZED, handleUnauthorized);
    return () => window.removeEventListener(EVENT_UNAUTHORIZED, handleUnauthorized);
  }, [logout]);

  return (
    <AuthContext.Provider value={{
      token,
      user,
      login,
      logout,
      isAuthenticated: !!token,
    }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
