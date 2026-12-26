// frontend/src/pages/NuevoPacientePage.tsx
// Paso 1: Creación del Paciente — campos requeridos + opcionales

import { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card, Button, Input } from '../components/ui';
import {
  User,
  Hash,
  Calendar,
  ChevronRight,
  Phone,
  Mail,
  MapPin,
  AlertTriangle,
  AlertCircle,
  CheckCircle2,
  Loader2,
  Eye,
  Edit3,
  X,
} from 'lucide-react';
import { api, verificarCedula } from '../services/api';
import { usePacienteStore } from '../stores/pacienteStore';
import type { Paciente, GrupoSanguineo } from '../types';

interface PacienteDuplicadoInfo {
  id_paciente: string;
  nro_expediente: string;
  nombres: string;
  apellidos: string;
  nombre_completo: string;
  cedula_identidad: string;
  tipo_documento?: string;
}

interface FormData {
  nombres: string;
  apellidos: string;
  cedula: string;
  fecha_nacimiento: string;
  sexo: string;
  estado_civil: string;
  ocupacion: string;
  telefono: string;
  telefono_alt: string;
  correo: string;
  direccion: string;
  eps: string;
  regimen: string;
  grupo_sanguineo: string;
  observaciones: string;
}

const SOLO_MAYUSCULA = (v: string) => v.toUpperCase();

const GRUPOS_SANGUINEOS: GrupoSanguineo[] = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'];

export const NuevoPacientePage: React.FC = () => {
  const navigate = useNavigate();
  const { setPacienteCreado } = usePacienteStore();
  const [form, setForm] = useState<FormData>({
    nombres: '',
    apellidos: '',
    cedula: '',
    fecha_nacimiento: '',
    sexo: '',
    estado_civil: '',
    ocupacion: '',
    telefono: '',
    telefono_alt: '',
    correo: '',
    direccion: '',
    eps: '',
    regimen: 'Particular',
    grupo_sanguineo: '',
    observaciones: '',
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // Estados de verificación de cédula única y modal llamativo
  const [pacienteDuplicado, setPacienteDuplicado] = useState<PacienteDuplicadoInfo | null>(null);
  const [verificandoCedula, setVerificandoCedula] = useState(false);
  const [cedulaDisponible, setCedulaDisponible] = useState<boolean | null>(null);
  const [mostrarModalDuplicado, setMostrarModalDuplicado] = useState(false);
  const cedulaInputRef = useRef<HTMLInputElement | null>(null);
  const alertaRef = useRef<HTMLDivElement | null>(null);

  // Función unificada de verificación de cédula
  const ejecutarVerificacionCedula = async (valorCedula?: string, abrirModal: boolean = false) => {
    const raw = valorCedula !== undefined ? valorCedula : form.cedula;
    const digitos = raw.replace(/\D/g, '');
    if (digitos.length < 4) {
      setPacienteDuplicado(null);
      setCedulaDisponible(null);
      return;
    }

    setVerificandoCedula(true);
    try {
      const res = await verificarCedula(digitos);
      if (res.existe && res.paciente) {
        setPacienteDuplicado(res.paciente);
        setCedulaDisponible(false);
        if (abrirModal) {
          setMostrarModalDuplicado(true);
        }
      } else {
        setPacienteDuplicado(null);
        setCedulaDisponible(true);
      }
    } catch {
      // Fallo de red silencioso
    } finally {
      setVerificandoCedula(false);
    }
  };

  // Verificación en segundo plano al escribir (debounce 400ms)
  useEffect(() => {
    const digitos = form.cedula.replace(/\D/g, '');
    if (digitos.length < 4) {
      setPacienteDuplicado(null);
      setCedulaDisponible(null);
      return;
    }

    const timer = setTimeout(() => {
      ejecutarVerificacionCedula(form.cedula, false);
    }, 400);

    return () => clearTimeout(timer);
  }, [form.cedula]);

  // Al salir del campo de cédula (onBlur) para rellenar el siguiente campo
  const handleCedulaBlur = () => {
    const digitos = form.cedula.replace(/\D/g, '');
    if (digitos.length >= 4) {
      ejecutarVerificacionCedula(form.cedula, true);
    }
  };

  const handleLimpiarCedula = () => {
    setMostrarModalDuplicado(false);
    setForm((prev) => ({ ...prev, cedula: '' }));
    setPacienteDuplicado(null);
    setCedulaDisponible(null);
    setTimeout(() => {
      cedulaInputRef.current?.focus();
    }, 80);
  };

  const handleChange = (campo: keyof FormData, valor: string) => {
    if (campo === 'nombres' || campo === 'apellidos') {
      valor = SOLO_MAYUSCULA(valor);
    }
    if (campo === 'cedula') {
      const digitos = valor.replace(/\D/g, '').slice(0, 10);
      let formateado = digitos;
      if (digitos.length > 3) {
        const grupos: string[] = [];
        let idx = digitos.length;
        while (idx > 0) {
          const inicio = Math.max(0, idx - 3);
          grupos.unshift(digitos.slice(inicio, idx));
          idx = inicio;
        }
        formateado = grupos.join('.');
      }
      valor = formateado;
    }
    if (campo === 'telefono' || campo === 'telefono_alt') {
      const digitos = valor.replace(/\D/g, '').slice(0, 11);
      if (digitos.length === 0) {
        valor = '';
      } else if (digitos.length <= 4) {
        valor = digitos;
      } else {
        const prefijo = digitos.slice(0, 4);
        const resto = digitos.slice(4);
        const grupos: string[] = [];
        let idx = resto.length;
        while (idx > 0) {
          const inicio = Math.max(0, idx - 4);
          grupos.unshift(resto.slice(inicio, idx));
          idx = inicio;
        }
        valor = `${prefijo}-${grupos.join('.')}`;
      }
    }
    if (campo === 'correo') {
      valor = valor.toLowerCase().replace(/[^a-z0-9@._-]/g, '');
    }
    setForm((prev) => ({ ...prev, [campo]: valor }));
  };

  const calcularEdad = (fecha: string): number => {
    if (!fecha) return 0;
    const hoy = new Date();
    const nac = new Date(fecha + 'T00:00:00');
    let edad = hoy.getFullYear() - nac.getFullYear();
    const mes = hoy.getMonth() - nac.getMonth();
    if (mes < 0 || (mes === 0 && hoy.getDate() < nac.getDate())) edad--;
    return Math.max(0, edad);
  };

  const formatearFechaVE = (fecha: string): string => {
    if (!fecha) return '';
    const d = new Date(fecha + 'T00:00:00');
    return d.toLocaleDateString('es-VE', {
      year: 'numeric', month: 'long', day: 'numeric',
      timeZone: 'America/Caracas',
    });
  };

  const validar = (): string | null => {
    const errs: string[] = [];
    if (!form.nombres.trim()) errs.push('Nombres es requerido');
    if (!form.apellidos.trim()) errs.push('Apellidos es requerido');
    if (!form.cedula.trim()) errs.push('Cédula es requerida');
    const digitos = form.cedula.replace(/\D/g, '');
    if (digitos.length < 4) errs.push('La cédula debe tener al menos 4 dígitos');
    if (digitos.length > 10) errs.push('La cédula no puede tener más de 10 dígitos');
    if (!form.fecha_nacimiento) errs.push('Fecha de nacimiento es requerida');
    if (calcularEdad(form.fecha_nacimiento) < 0) errs.push('Fecha de nacimiento inválida');
    if (calcularEdad(form.fecha_nacimiento) > 130) errs.push('Edad parece incorrecta');
    if (!form.sexo) errs.push('Sexo es requerido');
    if (!form.estado_civil) errs.push('Estado civil es requerido');
    if (!form.ocupacion.trim()) errs.push('Ocupación es requerida');
    if (form.correo && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.correo)) {
      errs.push('Correo electrónico no válido');
    }
    return errs.length ? errs.join('. ') : null;
  };

  const handleSubmit = async () => {
    if (pacienteDuplicado) {
      setError('No es posible registrar el paciente: la cédula ya se encuentra asignada a un expediente activo.');
      alertaRef.current?.scrollIntoView({ behavior: 'smooth', block: 'center' });
      return;
    }

    const err = validar();
    if (err) { setError(err); return; }
    setError('');
    setLoading(true);

    try {
      const cedulaSinPuntos = form.cedula.replace(/\D/g, '');

      const payload: Record<string, unknown> = {
        tipo_documento: 'CC',
        cedula_identidad: cedulaSinPuntos,
        nombres: form.nombres.trim(),
        apellidos: form.apellidos.trim(),
        fecha_nacimiento: form.fecha_nacimiento,
        sexo: form.sexo as 'F' | 'M' | 'Otro',
        estado_civil: form.estado_civil,
        ocupacion: form.ocupacion.trim(),
        regimen: 'Particular' as const,
      };
      if (form.telefono.trim()) payload.telefono = form.telefono.trim();
      if (form.telefono_alt.trim()) payload.telefono_alt = form.telefono_alt.trim();
      if (form.correo.trim()) payload.correo = form.correo.trim();
      if (form.direccion.trim()) payload.direccion = form.direccion.trim();
      if (form.eps.trim()) payload.eps = form.eps.trim();
      if (form.grupo_sanguineo) payload.grupo_sanguineo = form.grupo_sanguineo;
      if (form.observaciones.trim()) payload.observaciones = form.observaciones.trim();

      const data = await api.request<Record<string, unknown>>('/pacientes/', {
        method: 'POST',
        body: JSON.stringify(payload),
      });

      const paciente: Paciente = {
        id_paciente: data.id as string,
        nro_expediente: data.nro_expediente as string,
        cedula_identidad: data.cedula_identidad as string,
        tipo_documento: data.tipo_documento as any,
        nombres: data.nombres as string,
        apellidos: data.apellidos as string,
        fecha_nacimiento: data.fecha_nacimiento as string,
        sexo: data.sexo as any,
        estado_civil: (data.estado_civil as string) || '',
        direccion: (data.direccion as string) || '',
        telefono: (data.telefono as string) || '',
        telefono_alt: (data.telefono_alt as string) || '',
        correo: (data.correo as string) || '',
        ocupacion: (data.ocupacion as string) || '',
        grupo_sanguineo: (data.grupo_sanguineo as any) || undefined,
        eps: (data.eps as string) || '',
        regimen: (data.regimen as any) || 'Particular',
        observaciones_generales: (data.observaciones as string) || '',
        fecha_registro: (data.created_at as string) || new Date().toISOString(),
        activo: true,
      };

      setPacienteCreado(paciente);
      navigate('/pacientes/nuevo/especialidad');
    } catch (e: any) {
      if (e.status === 409) {
        const rawDetail = e.body?.detail || e.body?.detalle;
        if (rawDetail && typeof rawDetail === 'object' && rawDetail.id_paciente) {
          setPacienteDuplicado({
            id_paciente: rawDetail.id_paciente,
            nro_expediente: rawDetail.nro_expediente,
            nombres: rawDetail.nombre_completo || '',
            apellidos: '',
            nombre_completo: rawDetail.nombre_completo || 'Paciente existente',
            cedula_identidad: rawDetail.cedula_identidad || form.cedula,
          });
          setCedulaDisponible(false);
          setMostrarModalDuplicado(true);
        } else {
          ejecutarVerificacionCedula(form.cedula, true);
        }
        setError('Ya existe un paciente con esta cédula de identidad en el sistema.');
        setTimeout(() => {
          alertaRef.current?.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }, 50);
      } else {
        setError(e.message || 'Error al crear paciente');
      }
    } finally {
      setLoading(false);
    }
  };

  const edad = calcularEdad(form.fecha_nacimiento);

  return (
    <div style={{ maxWidth: 800, margin: '0 auto' }}>
      {/* ── MODAL ULTRA LLAMATIVO (Alerta Crítica al salir del campo) ── */}
      {mostrarModalDuplicado && pacienteDuplicado && (
        <div
          role="dialog"
          aria-modal="true"
          style={{
            position: 'fixed',
            inset: 0,
            zIndex: 99999,
            background: 'rgba(10, 15, 30, 0.85)',
            backdropFilter: 'blur(8px)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            padding: '20px',
            animation: 'fadeIn 0.2s ease-out',
          }}
          onClick={(e) => {
            if (e.target === e.currentTarget) setMostrarModalDuplicado(false);
          }}
        >
          <div
            style={{
              position: 'relative',
              width: '100%',
              maxWidth: '540px',
              borderRadius: '20px',
              background: 'var(--surface, #1e293b)',
              border: '3px solid #ef4444',
              boxShadow: '0 0 60px rgba(239, 68, 68, 0.55), 0 25px 50px -12px rgba(0, 0, 0, 0.95)',
              padding: '32px 28px',
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              textAlign: 'center',
              color: 'var(--text-primary)',
            }}
          >
            {/* Botón X para cerrar */}
            <button
              type="button"
              onClick={() => setMostrarModalDuplicado(false)}
              style={{
                position: 'absolute',
                top: '16px',
                right: '16px',
                background: 'rgba(255, 255, 255, 0.08)',
                border: 'none',
                borderRadius: '50%',
                width: '36px',
                height: '36px',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: 'var(--text-secondary)',
                cursor: 'pointer',
              }}
              title="Cerrar modal"
            >
              <X size={20} />
            </button>

            {/* Ícono gigante con pulso de advertencia */}
            <div
              style={{
                width: '76px',
                height: '76px',
                borderRadius: '50%',
                background: 'rgba(239, 68, 68, 0.16)',
                border: '2.5px solid #ef4444',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: '#ef4444',
                marginBottom: '16px',
                boxShadow: '0 0 30px rgba(239, 68, 68, 0.45)',
              }}
            >
              <AlertTriangle size={44} strokeWidth={2.6} />
            </div>

            {/* Badge */}
            <div style={{ display: 'flex', gap: '8px', marginBottom: '8px' }}>
              <span
                style={{
                  background: '#dc2626',
                  color: '#ffffff',
                  fontSize: '0.74rem',
                  fontWeight: 900,
                  padding: '4px 14px',
                  borderRadius: '999px',
                  textTransform: 'uppercase',
                  letterSpacing: '0.08em',
                }}
              >
                🚨 CÉDULA YA REGISTRADA
              </span>
            </div>

            {/* Título de Alerta */}
            <h3
              style={{
                margin: '4px 0 10px 0',
                fontSize: '1.4rem',
                fontWeight: 900,
                color: '#ef4444',
                letterSpacing: '-0.01em',
              }}
            >
              ¡PACIENTE YA EXISTE EN EL SISTEMA!
            </h3>

            {/* Descripción clara */}
            <p
              style={{
                margin: '0 0 18px 0',
                fontSize: '0.94rem',
                color: 'var(--text-secondary)',
                lineHeight: '1.5',
              }}
            >
              Al salir del campo cédula, el sistema detectó que el documento{' '}
              <strong style={{ color: 'var(--text-primary)', fontWeight: 800 }}>{form.cedula}</strong>{' '}
              ya está vinculado a una historia médica activa.
            </p>

            {/* Ficha Resumen del Paciente Existente */}
            <div
              style={{
                width: '100%',
                background: 'var(--bg-elevated, #0f172a)',
                border: '1.5px solid rgba(239, 68, 68, 0.35)',
                borderRadius: '12px',
                padding: '16px 20px',
                marginBottom: '22px',
                textAlign: 'left',
                display: 'flex',
                flexDirection: 'column',
                gap: '10px',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid rgba(255,255,255,0.06)', paddingBottom: '8px' }}>
                <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', fontWeight: 600 }}>
                  Paciente Existente:
                </span>
                <span style={{ fontSize: '1rem', fontWeight: 800, color: 'var(--text-primary)' }}>
                  {pacienteDuplicado.nombre_completo}
                </span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid rgba(255,255,255,0.06)', paddingBottom: '8px' }}>
                <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', fontWeight: 600 }}>
                  N° de Expediente:
                </span>
                <span style={{ fontSize: '1rem', fontWeight: 800, color: 'var(--primary, #0284c7)' }}>
                  {pacienteDuplicado.nro_expediente}
                </span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', fontWeight: 600 }}>
                  Cédula en Expediente:
                </span>
                <span style={{ fontSize: '1rem', fontWeight: 800, color: 'var(--text-primary)' }}>
                  {pacienteDuplicado.cedula_identidad}
                </span>
              </div>
            </div>

            {/* Acciones de Alto Impacto */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', width: '100%' }}>
              <Button
                variant="danger"
                size="lg"
                block
                onClick={() => {
                  setMostrarModalDuplicado(false);
                  navigate(`/pacientes/${pacienteDuplicado.id_paciente}`);
                }}
                leftIcon={<Eye size={20} />}
              >
                Abrir Expediente del Paciente
              </Button>
              <Button
                variant="secondary"
                size="md"
                block
                onClick={handleLimpiarCedula}
                leftIcon={<Edit3 size={16} />}
              >
                Corregir Número de Cédula
              </Button>
            </div>
          </div>
        </div>
      )}

      <div style={{ marginBottom: '24px' }}>
        <h2 style={{ fontSize: '1.5rem', fontWeight: 800, color: 'var(--text-primary)' }}>
          Nuevo Paciente
        </h2>
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>
          Complete los datos del paciente para crear su expediente
        </p>
      </div>

      {/* ── ALERTA LLAMATIVA: CÉDULA YA REGISTRADA ── */}
      {pacienteDuplicado && (
        <div
          ref={alertaRef}
          role="alert"
          style={{
            padding: '22px 24px',
            marginBottom: '24px',
            borderRadius: '14px',
            background: 'linear-gradient(135deg, rgba(239, 68, 68, 0.16) 0%, rgba(185, 28, 28, 0.08) 100%)',
            border: '2px solid #ef4444',
            boxShadow: '0 12px 32px -4px rgba(239, 68, 68, 0.35), 0 0 0 1px rgba(239, 68, 68, 0.25)',
            display: 'flex',
            flexDirection: 'column',
            gap: '16px',
            animation: 'fadeIn 0.3s cubic-bezier(0.16, 1, 0.3, 1)',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'flex-start', gap: '16px' }}>
            <div
              style={{
                width: '48px',
                height: '48px',
                borderRadius: '12px',
                background: 'rgba(239, 68, 68, 0.2)',
                border: '1.5px solid rgba(239, 68, 68, 0.5)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: '#ef4444',
                flexShrink: 0,
                boxShadow: '0 0 15px rgba(239, 68, 68, 0.3)',
              }}
            >
              <AlertTriangle size={30} strokeWidth={2.5} />
            </div>
            <div style={{ flex: 1 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
                <h3
                  style={{
                    margin: 0,
                    fontSize: '1.1rem',
                    fontWeight: 900,
                    color: '#dc2626',
                    letterSpacing: '0.01em',
                  }}
                >
                  ⚠️ PACIENTE YA REGISTRADO EN EL SISTEMA
                </h3>
                <span
                  style={{
                    background: '#dc2626',
                    color: '#ffffff',
                    fontSize: '0.72rem',
                    fontWeight: 800,
                    padding: '3px 10px',
                    borderRadius: '999px',
                    letterSpacing: '0.04em',
                    textTransform: 'uppercase',
                  }}
                >
                  Cédula Existente
                </span>
              </div>
              <p
                style={{
                  margin: '8px 0 0 0',
                  fontSize: '0.9rem',
                  color: 'var(--text-primary)',
                  lineHeight: '1.45',
                }}
              >
                La cédula de identidad <strong>{form.cedula}</strong> ya pertenece a un paciente activo.
                Por normativa médica no se permite duplicar expedientes para evitar inconsistencias clínicas.
              </p>
            </div>
          </div>

          {/* Tarjeta con los datos del paciente existente */}
          <div
            style={{
              background: 'var(--surface)',
              border: '1px solid rgba(239, 68, 68, 0.35)',
              borderRadius: '10px',
              padding: '14px 18px',
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
              gap: '14px',
            }}
          >
            <div>
              <span style={{ fontSize: '0.72rem', color: 'var(--text-secondary)', textTransform: 'uppercase', fontWeight: 700, display: 'block' }}>
                Nombre Completo
              </span>
              <span style={{ fontSize: '1rem', fontWeight: 800, color: 'var(--text-primary)' }}>
                {pacienteDuplicado.nombre_completo}
              </span>
            </div>
            <div>
              <span style={{ fontSize: '0.72rem', color: 'var(--text-secondary)', textTransform: 'uppercase', fontWeight: 700, display: 'block' }}>
                N° de Expediente
              </span>
              <span style={{ fontSize: '1rem', fontWeight: 800, color: 'var(--primary, #0284c7)' }}>
                {pacienteDuplicado.nro_expediente}
              </span>
            </div>
            <div>
              <span style={{ fontSize: '0.72rem', color: 'var(--text-secondary)', textTransform: 'uppercase', fontWeight: 700, display: 'block' }}>
                Cédula Registrada
              </span>
              <span style={{ fontSize: '1rem', fontWeight: 800, color: 'var(--text-primary)' }}>
                {pacienteDuplicado.cedula_identidad}
              </span>
            </div>
          </div>

          {/* Botones de acción */}
          <div style={{ display: 'flex', gap: '12px', justifyContent: 'flex-end', flexWrap: 'wrap', marginTop: '4px' }}>
            <Button
              variant="secondary"
              size="sm"
              onClick={handleLimpiarCedula}
              leftIcon={<Edit3 size={15} />}
            >
              Corregir Cédula
            </Button>
            <Button
              variant="danger"
              size="sm"
              onClick={() => navigate(`/pacientes/${pacienteDuplicado.id_paciente}`)}
              leftIcon={<Eye size={16} />}
            >
              Ver Expediente del Paciente
            </Button>
          </div>
        </div>
      )}

      <Card bodyStyle={{ padding: '24px' }}>
        {error && !pacienteDuplicado && (
          <div style={{
            padding: '12px', marginBottom: '16px', borderRadius: 'var(--radius-md)',
            background: 'var(--danger-light)', border: '1px solid var(--danger)',
            fontSize: '0.85rem', color: 'var(--danger)',
          }}>
            {error}
          </div>
        )}

        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {/* ── DATOS OBLIGATORIOS ── */}
          <h3 style={{ fontSize: '1rem', fontWeight: 700, color: 'var(--text-primary)', margin: 0 }}>
            Datos Obligatorios
          </h3>

          <div className="hce-grid-2">
            <div>
              <label style={labelStyle}>Nombres</label>
              <Input
                placeholder="Nombres"
                value={form.nombres}
                onChange={(e) => handleChange('nombres', e.target.value)}
                leftIcon={<User size={16} />}
              />
            </div>
            <div>
              <label style={labelStyle}>Apellidos</label>
              <Input
                placeholder="Apellidos"
                value={form.apellidos}
                onChange={(e) => handleChange('apellidos', e.target.value)}
                leftIcon={<User size={16} />}
              />
            </div>
          </div>

          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
              <label style={{ ...labelStyle, marginBottom: 0 }}>Cédula de Identidad</label>
              {verificandoCedula && (
                <span style={{ fontSize: '0.75rem', color: 'var(--primary)', display: 'flex', alignItems: 'center', gap: '4px' }}>
                  <Loader2 size={13} className="spin" /> Verificando disponibilidad...
                </span>
              )}
              {cedulaDisponible === true && !verificandoCedula && form.cedula.replace(/\D/g, '').length >= 4 && (
                <span style={{ fontSize: '0.75rem', color: 'var(--success, #10b981)', display: 'flex', alignItems: 'center', gap: '4px', fontWeight: 600 }}>
                  <CheckCircle2 size={13} /> Cédula disponible
                </span>
              )}
              {pacienteDuplicado && (
                <span style={{ fontSize: '0.75rem', color: '#ef4444', display: 'flex', alignItems: 'center', gap: '4px', fontWeight: 700 }}>
                  <AlertCircle size={13} /> Cédula ya registrada
                </span>
              )}
            </div>
            <Input
              ref={cedulaInputRef}
              placeholder="14.063.005"
              value={form.cedula}
              onChange={(e) => handleChange('cedula', e.target.value)}
              onBlur={handleCedulaBlur}
              leftIcon={<Hash size={16} color={pacienteDuplicado ? '#ef4444' : undefined} />}
              style={pacienteDuplicado ? { borderColor: '#ef4444', background: 'rgba(239, 68, 68, 0.05)' } : undefined}
            />
            {pacienteDuplicado ? (
              <div
                style={{
                  marginTop: '8px',
                  padding: '10px 14px',
                  borderRadius: '8px',
                  background: 'rgba(239, 68, 68, 0.1)',
                  border: '1.5px solid rgba(239, 68, 68, 0.4)',
                  fontSize: '0.82rem',
                  color: '#dc2626',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  gap: '12px',
                }}
              >
                <span>
                  <strong>⚠️ Ya registrada a:</strong> {pacienteDuplicado.nombre_completo} ({pacienteDuplicado.nro_expediente})
                </span>
                <button
                  type="button"
                  onClick={() => navigate(`/pacientes/${pacienteDuplicado.id_paciente}`)}
                  style={{
                    background: 'none',
                    border: 'none',
                    color: '#dc2626',
                    textDecoration: 'underline',
                    fontWeight: 800,
                    cursor: 'pointer',
                    fontSize: '0.82rem',
                    padding: 0,
                    whiteSpace: 'nowrap',
                  }}
                >
                  Abrir expediente →
                </button>
              </div>
            ) : (
              <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '4px', display: 'block' }}>
                Escriba solo los dígitos, el formato se genera automáticamente
              </span>
            )}
          </div>

          <div>
            <label style={labelStyle}>Fecha de Nacimiento</label>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 120px', gap: '12px', alignItems: 'center' }}>
              <Input
                type="date"
                value={form.fecha_nacimiento}
                onChange={(e) => handleChange('fecha_nacimiento', e.target.value)}
                leftIcon={<Calendar size={16} />}
              />
              <div style={{
                padding: '8px 12px', borderRadius: 'var(--radius-md)',
                background: 'var(--bg-elevated)', fontWeight: 700,
                textAlign: 'center', fontSize: '1.1rem',
                color: edad > 0 ? 'var(--text-primary)' : 'var(--text-secondary)',
              }}>
                {edad > 0 ? `${edad} años` : '--'}
              </div>
            </div>
          </div>

          <div className="hce-grid-2">
            <div>
              <label style={labelStyle}>Sexo</label>
              <select
                value={form.sexo}
                onChange={(e) => handleChange('sexo', e.target.value)}
                style={selectStyle}
              >
                <option value="">Seleccionar</option>
                <option value="F">Femenino</option>
                <option value="M">Masculino</option>
                <option value="Otro">Otro</option>
              </select>
            </div>
            <div>
              <label style={labelStyle}>Estado Civil</label>
              <select
                value={form.estado_civil}
                onChange={(e) => handleChange('estado_civil', e.target.value)}
                style={selectStyle}
              >
                <option value="">Seleccionar</option>
                <option value="Soltero/a">Soltero/a</option>
                <option value="Casado/a">Casado/a</option>
                <option value="Divorciado/a">Divorciado/a</option>
                <option value="Viudo/a">Viudo/a</option>
                <option value="Unión Libre">Unión Libre</option>
              </select>
            </div>
          </div>

          <div>
            <label style={labelStyle}>Ocupación</label>
            <Input
              placeholder="Ocupación del paciente"
              value={form.ocupacion}
              onChange={(e) => handleChange('ocupacion', e.target.value)}
              leftIcon={<User size={16} />}
            />
          </div>

          {/* ── INFORMACIÓN DE CONTACTO (OPCIONAL) ── */}
          <div style={{ borderTop: '1px solid var(--border-color)', paddingTop: '16px' }}>
            <h3 style={{ fontSize: '1rem', fontWeight: 700, color: 'var(--text-primary)', margin: '0 0 16px 0' }}>
              Información de Contacto <span style={{ fontWeight: 400, fontSize: '0.8rem', color: 'var(--text-secondary)' }}>(opcional)</span>
            </h3>
            <div className="hce-grid-2">
              <div>
                <label style={labelStyle}>Teléfono</label>
                <Input
                  placeholder="0424-347.5271"
                  value={form.telefono}
                  onChange={(e) => handleChange('telefono', e.target.value)}
                  leftIcon={<Phone size={16} />}
                />
              </div>
              <div>
                <label style={labelStyle}>Teléfono Alternativo</label>
                <Input
                  placeholder="0412-347.5271"
                  value={form.telefono_alt}
                  onChange={(e) => handleChange('telefono_alt', e.target.value)}
                  leftIcon={<Phone size={16} />}
                />
              </div>
            </div>
            <div style={{ marginTop: '16px' }}>
              <label style={labelStyle}>Correo Electrónico</label>
              <Input
                placeholder="paciente@correo.com"
                value={form.correo}
                onChange={(e) => handleChange('correo', e.target.value)}
                leftIcon={<Mail size={16} />}
              />
            </div>
          </div>

          {/* ── INFORMACIÓN ADICIONAL (OPCIONAL) ── */}
          <div style={{ borderTop: '1px solid var(--border-color)', paddingTop: '16px' }}>
            <h3 style={{ fontSize: '1rem', fontWeight: 700, color: 'var(--text-primary)', margin: '0 0 16px 0' }}>
              Información Adicional <span style={{ fontWeight: 400, fontSize: '0.8rem', color: 'var(--text-secondary)' }}>(opcional)</span>
            </h3>
            <div>
              <label style={labelStyle}>Dirección</label>
              <Input
                placeholder="Dirección de residencia"
                value={form.direccion}
                onChange={(e) => handleChange('direccion', e.target.value)}
                leftIcon={<MapPin size={16} />}
              />
            </div>
            <div className="hce-grid-2" style={{ marginTop: '16px' }}>
              <div>
                <label style={labelStyle}>EPS</label>
                <Input
                  placeholder="Empresa Prestadora de Salud"
                  value={form.eps}
                  onChange={(e) => handleChange('eps', e.target.value)}
                />
              </div>
              <div>
                <label style={labelStyle}>Grupo Sanguíneo</label>
                <select
                  value={form.grupo_sanguineo}
                  onChange={(e) => handleChange('grupo_sanguineo', e.target.value)}
                  style={selectStyle}
                >
                  <option value="">No especificado</option>
                  {GRUPOS_SANGUINEOS.map((g) => (
                    <option key={g} value={g}>{g}</option>
                  ))}
                </select>
              </div>
            </div>
            <div style={{ marginTop: '16px' }}>
              <label style={labelStyle}>Régimen</label>
              <select
                value={form.regimen}
                onChange={(e) => handleChange('regimen', e.target.value)}
                style={selectStyle}
              >
                <option value="Contributivo">Contributivo</option>
                <option value="Subsidiado">Subsidiado</option>
                <option value="Particular">Particular</option>
                <option value="Otro">Otro</option>
              </select>
            </div>
            <div style={{ marginTop: '16px' }}>
              <label style={labelStyle}>Observaciones</label>
              <textarea
                placeholder="Notas adicionales sobre el paciente"
                value={form.observaciones}
                onChange={(e) => handleChange('observaciones', e.target.value)}
                style={{
                  width: '100%', minHeight: '80px', padding: '10px 12px',
                  borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)',
                  background: 'var(--surface)', color: 'var(--text-primary)',
                  fontSize: '0.9rem', resize: 'vertical', outline: 'none',
                  fontFamily: 'inherit',
                }}
              />
            </div>
          </div>

          {/* ── INFO AUTOMÁTICA ── */}
          <div style={{
            padding: '12px', borderRadius: 'var(--radius-md)',
            background: 'var(--bg-elevated)', border: '1px solid var(--border-color)',
          }}>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginBottom: '4px' }}>
              Fecha de Evaluación (para la consulta)
            </div>
            <div style={{ fontWeight: 700, color: 'var(--text-primary)' }}>
              {formatearFechaVE(new Date().toISOString().split('T')[0])}
            </div>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '2px' }}>
              Huso: America/Caracas (UTC-4) — se asignará automáticamente al crear la consulta
            </div>
          </div>

          <div style={{
            padding: '12px', borderRadius: 'var(--radius-md)',
            background: 'var(--bg-elevated)', border: '1px solid var(--border-color)',
          }}>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginBottom: '4px' }}>
              Número de Expediente
            </div>
            <div style={{ fontWeight: 700, color: 'var(--text-primary)' }}>
              Se generará automáticamente
            </div>
          </div>

          {/* ── ACCIONES ── */}
          <div style={{ display: 'flex', gap: '12px', justifyContent: 'flex-end', marginTop: '8px' }}>
            <Button variant="ghost" onClick={() => navigate('/pacientes')}>
              Cancelar
            </Button>
            <Button
              onClick={handleSubmit}
              disabled={loading || Boolean(pacienteDuplicado)}
              variant={pacienteDuplicado ? 'secondary' : 'primary'}
            >
              {loading ? (
                'Creando...'
              ) : pacienteDuplicado ? (
                '⚠️ Cédula ya registrada'
              ) : (
                <>
                  Crear Paciente y Continuar
                  <ChevronRight size={16} style={{ marginLeft: '6px' }} />
                </>
              )}
            </Button>
          </div>
        </div>
      </Card>
    </div>
  );
};

const labelStyle: React.CSSProperties = {
  display: 'block', fontSize: '0.8rem', fontWeight: 600,
  color: 'var(--text-secondary)', marginBottom: '6px',
};

const selectStyle: React.CSSProperties = {
  width: '100%', padding: '10px 12px', borderRadius: 'var(--radius-md)',
  border: '1px solid var(--border-color)', background: 'var(--surface)',
  color: 'var(--text-primary)', fontSize: '0.9rem', outline: 'none',
};
