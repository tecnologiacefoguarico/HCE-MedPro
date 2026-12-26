// frontend/src/stores/pacienteStore.ts
// Memoria temporal del paciente recién creado (Step 2: estado + DB)
import { create } from 'zustand';
import type { Paciente } from '../types';

interface PacienteState {
  pacienteCreado: Paciente | null;
  step: 'idle' | 'creado' | 'especialidad_seleccionada';
  setPacienteCreado: (p: Paciente) => void;
  limpiar: () => void;
  setStep: (s: 'idle' | 'creado' | 'especialidad_seleccionada') => void;
}

export const usePacienteStore = create<PacienteState>((set) => ({
  pacienteCreado: null,
  step: 'idle',
  setPacienteCreado: (p) => set({ pacienteCreado: p, step: 'creado' }),
  limpiar: () => set({ pacienteCreado: null, step: 'idle' }),
  setStep: (s) => set({ step: s }),
}));
