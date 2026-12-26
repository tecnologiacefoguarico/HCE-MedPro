// frontend/src/services/api.ts
// Cliente HTTP centralizado con JWT auto-refresh

import { storage } from '../utils/storage';

export const API_BASE = '/api/v1';
const TOKEN_KEY = 'hce_token';
const REFRESH_KEY = 'hce_refresh';
const USER_KEY = 'hce_user';

export interface ApiError {
  detalle?: string;
  detail?: string | { mensaje?: string; [key: string]: any };
  errores?: { campo: string; mensaje: string; tipo: string }[];
  [key: string]: any;
}

class ApiClient {
  private refreshing: Promise<boolean> | null = null;

  getToken(): string | null {
    return storage.getItem(TOKEN_KEY);
  }
  getRefresh(): string | null {
    return storage.getItem(REFRESH_KEY);
  }
  getUser<T>(): T | null {
    const u = storage.getItem(USER_KEY);
    return u ? JSON.parse(u) : null;
  }
  setSession(token: string, refresh: string, user: unknown) {
    storage.setItem(TOKEN_KEY, token);
    storage.setItem(REFRESH_KEY, refresh);
    storage.setItem(USER_KEY, JSON.stringify(user));
  }
  clearSession() {
    storage.removeItem(TOKEN_KEY);
    storage.removeItem(REFRESH_KEY);
    storage.removeItem(USER_KEY);
  }

  private async refreshToken(): Promise<boolean> {
    const refresh = this.getRefresh();
    if (!refresh) return false;
    try {
      const r = await fetch(`${API_BASE}/auth/refresh`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh_token: refresh }),
      });
      if (!r.ok) return false;
      const data = await r.json();
      this.setSession(data.access_token, data.refresh_token, data.usuario);
      return true;
    } catch {
      return false;
    }
  }

  async request<T>(
    path: string,
    init: RequestInit & { skipAuth?: boolean } = {},
  ): Promise<T> {
    const { skipAuth, headers, ...rest } = init;
    const buildHeaders: Record<string, string> = {
      'Content-Type': 'application/json',
      ...((headers as Record<string, string>) || {}),
    };
    if (!skipAuth) {
      const token = this.getToken();
      if (token) buildHeaders.Authorization = `Bearer ${token}`;
    }

    let resp = await fetch(`${API_BASE}${path}`, {
      ...rest,
      headers: buildHeaders,
      credentials: 'include',
    });

    if (
      resp.status === 401 &&
      !skipAuth &&
      !path.includes('/auth/')
    ) {
      if (!this.refreshing) this.refreshing = this.refreshToken();
      const ok = await this.refreshing;
      this.refreshing = null;
      if (ok) {
        const newToken = this.getToken();
        buildHeaders.Authorization = `Bearer ${newToken}`;
        resp = await fetch(`${API_BASE}${path}`, {
          ...rest,
          headers: buildHeaders,
          credentials: 'include',
        });
      } else {
        this.clearSession();
      }
    }

    if (!resp.ok) {
      let body: ApiError | null = null;
      try {
        body = await resp.json();
      } catch {
        /* ignore */
      }
      const rawDetail = body?.detalle || body?.detail;
      const msg =
        (typeof rawDetail === 'string'
          ? rawDetail
          : (rawDetail as any)?.mensaje) ||
        body?.errores?.[0]?.mensaje ||
        `Error HTTP ${resp.status}`;
      throw new ApiCallError(resp.status, msg, body);
    }

    if (resp.status === 204) return null as T;
    return (await resp.json()) as T;
  }
}

export class ApiCallError extends Error {
  status: number;
  body: ApiError | null;
  constructor(status: number, message: string, body: ApiError | null) {
    super(message);
    this.name = 'ApiCallError';
    this.status = status;
    this.body = body;
  }
}

export const api = new ApiClient();

export async function login(correo: string, password: string) {
  return api.request<{
    access_token: string;
    refresh_token: string;
    expires_in: number;
    usuario: unknown;
  }>('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ correo, password }),
    skipAuth: true,
  });
}

// ── Consultas de Mastología ──────────────────────────────
export async function crearConsultaMastologia(payload: Record<string, unknown>) {
  return api.request<{ id: string; especialidad: string }>(
    '/consultas/mastologia',
    { method: 'POST', body: JSON.stringify(payload) },
  );
}

export async function obtenerConsultaMastologia(idConsulta: string) {
  return api.request<Record<string, unknown>>(`/consultas/mastologia/${idConsulta}`);
}

export async function listarConsultasMastologia(idPaciente: string) {
  return api.request<unknown[]>(`/consultas/mastologia/paciente/${idPaciente}`);
}

export async function actualizarConsultaMastologia(idConsulta: string, payload: Record<string, unknown>) {
  return api.request<Record<string, unknown>>(`/consultas/mastologia/${idConsulta}`, {
    method: 'PUT',
    body: JSON.stringify(payload),
  });
}

export async function reabrirConsultaMastologia(idConsulta: string) {
  return api.request<Record<string, unknown>>(`/consultas/mastologia/${idConsulta}/reabrir`, {
    method: 'POST',
  });
}

export async function firmarConsultaMastologia(idConsulta: string, informeFinal: string) {
  return api.request<unknown>(`/consultas/mastologia/${idConsulta}/firmar`, {
    method: 'POST',
    body: JSON.stringify({ informe_final: informeFinal, confirmacion: true }),
  });
}

// ── Consultas de Cirugía General ─────────────────────────
export async function crearConsultaCirugia(payload: Record<string, unknown>) {
  return api.request<{ id: string; especialidad: string }>(
    '/consultas/cirugia',
    { method: 'POST', body: JSON.stringify(payload) },
  );
}

export async function obtenerConsultaCirugia(idConsulta: string) {
  return api.request<Record<string, unknown>>(`/consultas/cirugia/${idConsulta}`);
}

export async function listarConsultasCirugia(idPaciente: string) {
  return api.request<unknown[]>(`/consultas/cirugia/paciente/${idPaciente}`);
}

export async function firmarConsultaCirugia(idConsulta: string, informeFinal: string) {
  return api.request<unknown>(`/consultas/cirugia/${idConsulta}/firmar`, {
    method: 'POST',
    body: JSON.stringify({ informe_final: informeFinal, confirmacion: true }),
  });
}

// ── Pacientes ────────────────────────────────────────────
export async function crearPaciente(payload: Record<string, unknown>) {
  return api.request<Record<string, unknown>>('/pacientes/', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function obtenerPaciente(id: string) {
  return api.request<Record<string, unknown>>(`/pacientes/${id}`);
}

// ── PACS / DICOM ─────────────────────────────────────────
export interface PACSEstudio {
  orthanc_study_id: string;
  study_instance_uid: string;
  study_description?: string;
  modalities?: string;
  study_date?: string;
  patient_name?: string;
}

export async function listarEstudiosPACS(cedula: string) {
  return api.request<{ estudios: PACSEstudio[] }>(`/pacs/estudios/${cedula}`);
}

export async function obtenerViewerUrl(orthancStudyId: string) {
  return api.request<{ ohif_url: string }>(`/pacs/viewer/${orthancStudyId}`);
}

// ── Consultas de Ginecología y Obstetricia ──────────────
export async function crearConsultaGinecologia(payload: Record<string, unknown>) {
  return api.request<{ id: string; especialidad: string }>(
    '/consultas/ginecologia',
    { method: 'POST', body: JSON.stringify(payload) },
  );
}

export async function obtenerConsultaGinecologia(idConsulta: string) {
  return api.request<Record<string, unknown>>(`/consultas/ginecologia/${idConsulta}`);
}

export async function listarConsultasGinecologia(idPaciente: string) {
  return api.request<unknown[]>(`/consultas/ginecologia/paciente/${idPaciente}`);
}

export async function firmarConsultaGinecologia(idConsulta: string, informeFinal: string) {
  return api.request<unknown>(`/consultas/ginecologia/${idConsulta}/firmar`, {
    method: 'POST',
    body: JSON.stringify({ informe_final: informeFinal, confirmacion: true }),
  });
}

// ── Adjuntos de Consulta ────────────────────────────────
export async function subirAdjuntoConsulta(idConsulta: string, file: File, categoria: string, descripcion?: string) {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('categoria', categoria);
  if (descripcion) formData.append('descripcion', descripcion);
  const token = api.getToken();
  const resp = await fetch(`${API_BASE}/adjuntos/consultas/${idConsulta}`, {
    method: 'POST',
    headers: token ? { Authorization: `Bearer ${token}` } : {},
    body: formData,
    credentials: 'include',
  });
  if (!resp.ok) {
    const body = await resp.json().catch(() => null);
    throw new ApiCallError(resp.status, body?.detalle || `Error HTTP ${resp.status}`, body);
  }
  return resp.json();
}

export async function listarAdjuntosConsulta(idConsulta: string) {
  return api.request<unknown[]>(`/adjuntos/consultas/${idConsulta}`);
}

export async function descargarAdjuntoUrl(idAdjunto: string): Promise<string> {
  const token = api.getToken();
  const url = `${API_BASE}/adjuntos/${idAdjunto}`;
  if (token) return `${url}?token=${token}`;
  return url;
}

export async function previewAdjuntoUrl(idAdjunto: string): Promise<string> {
  const token = api.getToken();
  const url = `${API_BASE}/adjuntos/${idAdjunto}/preview`;
  if (token) return `${url}?token=${token}`;
  return url;
}

export async function actualizarAdjunto(idAdjunto: string, payload: Record<string, unknown>) {
  return api.request<unknown>(`/adjuntos/${idAdjunto}`, {
    method: 'PATCH',
    body: JSON.stringify(payload),
  });
}

export async function eliminarAdjunto(idAdjunto: string) {
  return api.request<void>(`/adjuntos/${idAdjunto}`, { method: 'DELETE' });
}

// ── Reportes ─────────────────────────────────────────────
const MAPA_REPORTES: Record<string, string> = {
  'Mastología': 'mastologia',
  'Cirugía General': 'cirugia',
  'Cirugia General': 'cirugia',
  'Ginecología y Obstetricia': 'ginecologia',
};

export function obtenerReporteUrl(especialidad: string, idConsulta: string): string {
  const endpoint = MAPA_REPORTES[especialidad] || 'mastologia';
  const base = `${API_BASE}/reportes/${endpoint}/${idConsulta}`;
  const token = api.getToken();
  return token ? `${base}?token=${token}` : base;
}

export interface FiltrosReportePaciente {
  especialidad?: string;
  desde?: string;
  hasta?: string;
  incluirBorradores?: boolean;
}

export function obtenerReportePacienteUrl(
  idPaciente: string,
  filtros: FiltrosReportePaciente = {},
): string {
  const params = new URLSearchParams();
  const token = api.getToken();
  if (token) params.set('token', token);
  if (filtros.especialidad && filtros.especialidad !== 'todas' && filtros.especialidad !== 'pacs') {
    params.set('especialidad', filtros.especialidad);
  }
  if (filtros.desde) params.set('desde', filtros.desde);
  if (filtros.hasta) params.set('hasta', filtros.hasta);
  if (filtros.incluirBorradores === false) params.set('incluir_borradores', 'false');
  const qs = params.toString();
  return `${API_BASE}/reportes/paciente/${idPaciente}${qs ? `?${qs}` : ''}`;
}

export interface VerificacionCedulaResponse {
  existe: boolean;
  paciente?: {
    id_paciente: string;
    nro_expediente: string;
    nombres: string;
    apellidos: string;
    nombre_completo: string;
    cedula_identidad: string;
    tipo_documento: string;
    activo: boolean;
  };
}

export async function verificarCedula(cedula: string): Promise<VerificacionCedulaResponse> {
  const limpia = cedula.replace(/\D/g, '');
  if (!limpia) return { existe: false };
  return api.request<VerificacionCedulaResponse>(`/pacientes/verificar-cedula/${encodeURIComponent(limpia)}`);
}

