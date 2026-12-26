// frontend/src/stores/authStore.ts
import { create } from 'zustand';
import { api, login as apiLogin } from '../services/api';
import type { Usuario } from '../types';

interface AuthState {
  usuario: Usuario | null;
  loading: boolean;
  error: string | null;
  inicializado: boolean;

  inicializar: () => void;
  iniciarSesion: (correo: string, password: string) => Promise<boolean>;
  cerrarSesion: () => void;
  limpiarError: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  usuario: null,
  loading: false,
  error: null,
  inicializado: false,

  inicializar: () => {
    const u = api.getUser<Usuario>();
    if (u && api.getToken()) set({ usuario: u, inicializado: true });
    else set({ inicializado: true });
  },

  iniciarSesion: async (correo: string, password: string) => {
    set({ loading: true, error: null });
    try {
      const data = await apiLogin(correo, password);
      api.setSession(data.access_token, data.refresh_token, data.usuario);
      const usuario: Usuario = {
        id: (data.usuario as any).id,
        nombre: (data.usuario as any).nombres,
        apellido: (data.usuario as any).apellidos,
        cedula: '',
        correo: (data.usuario as any).correo,
        rol: (data.usuario as any).rol,
      };
      set({ usuario, loading: false });
      return true;
    } catch (e) {
      const msg = e instanceof Error ? e.message : 'Error de autenticación';
      set({ error: msg, loading: false });
      return false;
    }
  },

  cerrarSesion: () => {
    api.clearSession();
    set({ usuario: null });
  },

  limpiarError: () => set({ error: null }),
}));
