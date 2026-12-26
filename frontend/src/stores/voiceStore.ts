import { create } from 'zustand';
import { api } from '../services/api';

export interface VoiceTranscribeResult {
  texto: string;
  segmentos: { start: number; end: number; text: string }[];
  idioma: string | null;
}

interface VoiceState {
  grabando: boolean;
  transcribiendo: boolean;
  extrayendo: boolean;
  resultado: VoiceTranscribeResult | null;
  camposExtraidos: Record<string, unknown> | null;
  error: string | null;
  duracionMs: number;

  setGrabando: (g: boolean) => void;
  transcribirAudio: (blob: Blob, mimeType: string, especialidad?: string) => Promise<VoiceTranscribeResult | null>;
  extraerDatos: (texto: string, especialidad: string) => Promise<void>;
  limpiar: () => void;
}

export const useVoiceStore = create<VoiceState>((set) => ({
  grabando: false,
  transcribiendo: false,
  extrayendo: false,
  resultado: null,
  camposExtraidos: null,
  error: null,
  duracionMs: 0,

  setGrabando: (g) => set({ grabando: g }),

  transcribirAudio: async (blob, mimeType, especialidad) => {
    set({ transcribiendo: true, error: null, resultado: null });
    try {
      const formData = new FormData();
      const extension = mimeType.includes('webm') ? 'webm' : 'wav';
      formData.append('file', blob, `dictado.${extension}`);
      if (especialidad) {
        formData.append('especialidad', especialidad);
      }
      const token = api.getToken();
      const resp = await fetch('/api/v1/voice/transcribir', {
        method: 'POST',
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        body: formData,
        credentials: 'include',
      });
      if (!resp.ok) {
        const body = await resp.json().catch(() => null);
        throw new Error(body?.detalle || `Error HTTP ${resp.status}`);
      }
      const data: VoiceTranscribeResult = await resp.json();
      set({ resultado: data, transcribiendo: false });
      return data;
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : 'Error al transcribir audio';
      set({ error: msg, transcribiendo: false });
      return null;
    }
  },

  extraerDatos: async (texto, especialidad) => {
    set({ extrayendo: true, error: null });
    try {
      const data = await api.request<{ campos_extraidos: Record<string, unknown> }>(
        '/voice/extraer',
        {
          method: 'POST',
          body: JSON.stringify({ texto, especialidad }),
        },
      );
      set({ camposExtraidos: data.campos_extraidos, extrayendo: false });
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : 'Error al extraer datos';
      set({ error: msg, extrayendo: false });
    }
  },

  limpiar: () => set({
    grabando: false, transcribiendo: false, extrayendo: false,
    resultado: null, camposExtraidos: null, error: null, duracionMs: 0,
  }),
}));
