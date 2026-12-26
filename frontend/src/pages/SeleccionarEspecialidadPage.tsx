// frontend/src/pages/SeleccionarEspecialidadPage.tsx
// Paso 3: Selección de Consulta y Especialidad
// Después de crear paciente, elegir tipo de consulta y especialidad

import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card, Button } from '../components/ui';
import { Activity, Syringe, Stethoscope, ChevronRight, User, ClipboardList } from 'lucide-react';
import { usePacienteStore } from '../stores/pacienteStore';
import type { Especialidad, TipoConsulta } from '../types';

interface OpcionEspecialidad {
  id: Especialidad;
  label: string;
  icon: React.ReactNode;
  color: string;
  bgColor: string;
  tiposConsulta: TipoConsulta[];
}

const ESPECIALIDADES: OpcionEspecialidad[] = [
  {
    id: 'Mastologia',
    label: 'Mastología',
    icon: <Activity size={28} />,
    color: '#8b5cf6',
    bgColor: '#8b5cf620',
    tiposConsulta: ['Primera Vez', 'Control', 'Seguimiento', 'Urgencia'],
  },
  {
    id: 'Cirugia General',
    label: 'Cirugía General',
    icon: <Syringe size={28} />,
    color: '#ec4899',
    bgColor: '#ec489920',
    tiposConsulta: ['Primera Vez', 'Control', 'Preoperatorio', 'Postoperatorio', 'Urgencia'],
  },
  {
    id: 'Ginecologia y Obstetricia',
    label: 'Ginecología y Obstetricia',
    icon: <Stethoscope size={28} />,
    color: '#f97316',
    bgColor: '#f9731620',
    tiposConsulta: ['Primera Vez', 'Control', 'Control Prenatal', 'Control Postparto', 'Citologia'],
  },
];

export const SeleccionarEspecialidadPage: React.FC = () => {
  const navigate = useNavigate();
  const { pacienteCreado } = usePacienteStore();
  const [especialidad, setEspecialidad] = useState<Especialidad | null>(null);
  const [tipoConsulta, setTipoConsulta] = useState<TipoConsulta | ''>('');

  if (!pacienteCreado) {
    navigate('/pacientes', { replace: true });
    return null;
  }

  const espSeleccionada = ESPECIALIDADES.find((e) => e.id === especialidad);

  const handleContinuar = () => {
    if (!especialidad || !tipoConsulta) return;

    const rutas: Record<Especialidad, string> = {
      'Mastologia': `/pacientes/${pacienteCreado.id_paciente}/mastologia`,
      'Cirugia General': `/pacientes/${pacienteCreado.id_paciente}/cirugia`,
      'Ginecologia y Obstetricia': `/pacientes/${pacienteCreado.id_paciente}/ginecologia`,
    };

    const rutaBase = rutas[especialidad];
    navigate(`${rutaBase}?tipo=${encodeURIComponent(tipoConsulta)}`);
  };

  return (
    <div style={{ maxWidth: 800, margin: '0 auto' }}>
      {/* Resumen del paciente creado */}
      <Card bodyStyle={{ padding: '16px', marginBottom: '24px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <div style={{
            width: '48px', height: '48px', borderRadius: '50%',
            background: 'linear-gradient(135deg, var(--primary), var(--accent))',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            color: 'white', fontWeight: 800, fontSize: '1.2rem',
          }}>
            {pacienteCreado.nombres.charAt(0)}{pacienteCreado.apellidos.charAt(0)}
          </div>
          <div>
            <div style={{ fontWeight: 700, color: 'var(--text-primary)' }}>
              {pacienteCreado.apellidos}, {pacienteCreado.nombres}
            </div>
            <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'flex', gap: '16px' }}>
              <span><ClipboardList size={12} /> Exp. {pacienteCreado.nro_expediente}</span>
              <span><User size={12} /> {pacienteCreado.cedula_identidad}</span>
            </div>
          </div>
        </div>
      </Card>

      <h2 style={{ fontSize: '1.3rem', fontWeight: 800, color: 'var(--text-primary)', marginBottom: '4px' }}>
        Seleccionar Consulta
      </h2>
      <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', marginBottom: '20px' }}>
        Elija la especialidad y el tipo de consulta para este paciente
      </p>

      <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
        {ESPECIALIDADES.map((esp) => (
          <div
            key={esp.id}
            onClick={() => { setEspecialidad(esp.id); setTipoConsulta(''); }}
            className="card"
            style={{
              display: 'flex', alignItems: 'center', gap: '16px', padding: '18px',
              cursor: 'pointer', borderRadius: 'var(--radius-lg)',
              border: especialidad === esp.id ? `2px solid ${esp.color}` : '1px solid var(--border-color)',
              background: especialidad === esp.id ? `${esp.bgColor}` : 'var(--surface)',
              transition: 'var(--transition)',
            }}
          >
            <div style={{
              padding: '12px', borderRadius: '12px',
              background: esp.bgColor, color: esp.color, display: 'flex',
            }}>
              {esp.icon}
            </div>
            <div style={{ flex: 1 }}>
              <div style={{ fontWeight: 700, color: 'var(--text-primary)', fontSize: '1.05rem' }}>
                {esp.label}
              </div>
              <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginTop: '2px', display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                {esp.tiposConsulta.map((t) => (
                  <span key={t} style={{
                    padding: '2px 8px', borderRadius: '4px',
                    background: 'var(--bg-elevated)', fontSize: '0.7rem',
                  }}>{t}</span>
                ))}
              </div>
            </div>
            <ChevronRight size={20} color="var(--text-secondary)" />
          </div>
        ))}
      </div>

      {/* Tipo de Consulta */}
      {especialidad && (
        <Card bodyStyle={{ padding: '20px', marginTop: '16px' }}>
          <label style={{
            display: 'block', fontSize: '0.85rem', fontWeight: 600,
            color: 'var(--text-secondary)', marginBottom: '12px',
          }}>
            Tipo de Consulta para {espSeleccionada?.label}
          </label>
          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
            {espSeleccionada?.tiposConsulta.map((t) => (
              <button
                key={t}
                onClick={() => setTipoConsulta(t)}
                style={{
                  padding: '8px 18px', borderRadius: '20px', border: 'none',
                  cursor: 'pointer', fontWeight: 600, fontSize: '0.85rem',
                  background: tipoConsulta === t ? espSeleccionada.color : 'var(--bg-elevated)',
                  color: tipoConsulta === t ? 'white' : 'var(--text-secondary)',
                  transition: 'var(--transition)',
                }}
              >
                {t}
              </button>
            ))}
          </div>

          <div style={{ display: 'flex', gap: '12px', justifyContent: 'flex-end', marginTop: '20px' }}>
            <Button variant="ghost" onClick={() => navigate(`/pacientes/${pacienteCreado.id_paciente}`)}>
              Ir al Expediente
            </Button>
            <Button onClick={handleContinuar} disabled={!tipoConsulta}>
              Iniciar Consulta
              <ChevronRight size={16} style={{ marginLeft: '6px' }} />
            </Button>
          </div>
        </Card>
      )}
    </div>
  );
};
