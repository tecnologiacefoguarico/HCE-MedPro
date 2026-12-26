// frontend/src/pages/PacientesPage.tsx
import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search, Plus, User, Phone, Calendar, X, Loader2 } from 'lucide-react';
import { Card, Button, Input } from '../components/ui';
import { api } from '../services/api';
import type { Paciente } from '../types';

interface Props {
  onSelectPaciente?: (id: string) => void;
}

export const PacientesPage: React.FC<Props> = ({ onSelectPaciente }) => {
  const navigate = useNavigate();
  const [pacientes, setPacientes] = useState<Paciente[]>([]);
  const [busqueda, setBusqueda] = useState('');
  const [debouncedBusqueda, setDebouncedBusqueda] = useState('');
  const [loading, setLoading] = useState(true);
  const [total, setTotal] = useState(0);

  // Debounce para evitar sobrecargar y condiciones de carrera al tipear rápido
  useEffect(() => {
    const handler = setTimeout(() => {
      setDebouncedBusqueda(busqueda.trim());
    }, 250);

    return () => clearTimeout(handler);
  }, [busqueda]);

  useEffect(() => {
    let activo = true;
    const ejecutar = async () => {
      setLoading(true);
      try {
        let path: string;
        if (debouncedBusqueda) {
          const encoded = encodeURIComponent(debouncedBusqueda);
          path = `/pacientes/?q=${encoded}&busqueda=${encoded}&limit=50&por_pagina=50`;
        } else {
          path = `/pacientes/?limit=50&por_pagina=50`;
        }
        const data = await api.request<{ pacientes: Paciente[]; total: number }>(path);
        if (!activo) return;
        const mapped = (data.pacientes || []).map((p: any) => ({
          ...p,
          id_paciente: (p as any).id_paciente ?? (p as any).id,
        })) as Paciente[];
        setPacientes(mapped);
        setTotal(data.total ?? mapped.length);
      } catch {
        if (!activo) return;
        setPacientes([]);
        setTotal(0);
      } finally {
        if (activo) setLoading(false);
      }
    };

    ejecutar();

    return () => {
      activo = false;
    };
  }, [debouncedBusqueda]);

  const handleClick = (id: string) => {
    if (onSelectPaciente) onSelectPaciente(id);
    else navigate(`/pacientes/${id}`);
  };

  const handleLimpiarBusqueda = () => {
    setBusqueda('');
    setDebouncedBusqueda('');
  };

  return (
    <div style={{ maxWidth: 900, margin: '0 auto' }}>
      <div className="hce-toolbar-wrap" style={{ marginBottom: '20px' }}>
        <div>
          <h2 style={{ fontSize: '1.5rem', fontWeight: 800, color: 'var(--text-primary)' }}>Pacientes</h2>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>
            Expediente único de pacientes {total > 0 ? `(${total} registrados)` : ''}
          </p>
        </div>
        <Button leftIcon={<Plus size={16} />} onClick={() => navigate('/pacientes/nuevo')}>
          Nuevo Paciente
        </Button>
      </div>

      <div style={{ position: 'relative', marginBottom: '16px' }}>
        <Input
          placeholder="Buscar por cédula (ej. 8349529, 8.349.529), nombre, apellido o expediente (ej. EXP-2026-0001)..."
          value={busqueda}
          onChange={(e) => setBusqueda(e.target.value)}
          leftIcon={<Search size={18} style={{ color: 'var(--text-secondary)' }} />}
          rightIcon={
            loading ? (
              <Loader2 size={16} className="spin" style={{ color: 'var(--primary)', animation: 'spin 1s linear infinite' }} />
            ) : busqueda ? (
              <button
                type="button"
                onClick={handleLimpiarBusqueda}
                title="Limpiar búsqueda"
                style={{
                  background: 'none',
                  border: 'none',
                  cursor: 'pointer',
                  padding: '2px',
                  display: 'flex',
                  alignItems: 'center',
                  color: 'var(--text-secondary)',
                }}
              >
                <X size={16} />
              </button>
            ) : null
          }
        />
      </div>

      {debouncedBusqueda && !loading && (
        <div style={{ marginBottom: '12px', fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
          Resultados para <strong style={{ color: 'var(--text-primary)' }}>&ldquo;{debouncedBusqueda}&rdquo;</strong>: {pacientes.length} paciente(s)
        </div>
      )}

      {loading ? (
        <div style={{ textAlign: 'center', padding: '40px', color: 'var(--text-secondary)' }}>Cargando...</div>
      ) : pacientes.length === 0 ? (
        <Card>
          <div style={{ textAlign: 'center', padding: '20px', color: 'var(--text-secondary)' }}>
            <User size={48} style={{ opacity: 0.3, marginBottom: '12px' }} />
            <p>No se encontraron pacientes{busqueda ? ' con ese criterio' : ''}.</p>
          </div>
        </Card>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
          {pacientes.map((p) => (
            <div
              key={p.id_paciente}
              onClick={() => handleClick(p.id_paciente)}
              className="card hce-patient-row"
            >
              <div style={{
                width: '44px',
                height: '44px',
                borderRadius: '50%',
                background: 'linear-gradient(135deg, var(--primary), var(--accent))',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: 'white',
                fontWeight: 700,
                fontSize: '1.1rem',
                flexShrink: 0,
              }}>
                {p.nombres.charAt(0)}{p.apellidos.charAt(0)}
              </div>
              <div style={{ flex: 1 }}>
                <div style={{ fontWeight: 700, color: 'var(--text-primary)' }}>
                  {p.apellidos}, {p.nombres}
                </div>
                <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'flex', gap: '16px', marginTop: '2px' }}>
                  <span>{p.tipo_documento} {p.cedula_identidad}</span>
                  <span>Exp. {p.nro_expediente}</span>
                </div>
              </div>
              <div className="hce-patient-meta-right" style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', textAlign: 'right' }}>
                {p.telefono && <div style={{ display: 'flex', gap: '4px', alignItems: 'center', justifyContent: 'flex-end' }}>
                  <Phone size={12} /> {p.telefono}
                </div>}
                <div style={{ display: 'flex', gap: '4px', alignItems: 'center', justifyContent: 'flex-end', marginTop: '2px' }}>
                  <Calendar size={12} /> {p.fecha_nacimiento?.substring(0, 10)}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};