// frontend/src/stores/themeStore.ts
import { create } from 'zustand';
import { storage } from '../utils/storage';

type Theme = 'light' | 'dark';

interface ThemeState {
  theme: Theme;
  toggle: () => void;
}

const KEY = 'hce_theme';

export const useThemeStore = create<ThemeState>((set, get) => ({
  theme: (storage.getItem(KEY) as Theme) || 'light',
  toggle: () => {
    const next: Theme = get().theme === 'light' ? 'dark' : 'light';
    document.documentElement.dataset.theme = next;
    storage.setItem(KEY, next);
    set({ theme: next });
  },
}));

export function aplicarTemaInicial() {
  const t = (storage.getItem(KEY) as Theme) || 'light';
  document.documentElement.dataset.theme = t;
}