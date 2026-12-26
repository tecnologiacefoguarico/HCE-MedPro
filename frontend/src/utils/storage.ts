const mem = new Map<string, string>();

function isAvailable(): boolean {
  try {
    const k = '__hce_test__';
    localStorage.setItem(k, '1');
    localStorage.removeItem(k);
    return true;
  } catch {
    return false;
  }
}

const ok = isAvailable();

export const storage = {
  getItem(key: string): string | null {
    if (ok) {
      try { return localStorage.getItem(key); } catch { /* fallback */ }
    }
    return mem.get(key) ?? null;
  },
  setItem(key: string, value: string) {
    if (ok) {
      try { localStorage.setItem(key, value); return; } catch { /* fallback */ }
    }
    mem.set(key, value);
  },
  removeItem(key: string) {
    if (ok) {
      try { localStorage.removeItem(key); return; } catch { /* fallback */ }
    }
    mem.delete(key);
  },
};