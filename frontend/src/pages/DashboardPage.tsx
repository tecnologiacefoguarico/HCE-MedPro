// frontend/src/pages/DashboardPage.tsx
import React from 'react';
import { Users, Activity, FileText, Image, Calendar, Stethoscope } from 'lucide-react';
import { Card } from '../components/ui';
import { useAuthStore } from '../stores/authStore';

interface Props {
  onNavigate: (page: string) => void;
}

export const DashboardPage: React.FC<Props> = ({ onNavigate }) => {
  const { usuario } = useAuthStore();

  const cards = [
    { icon: Users, label: 'Pacientes', desc: 'Gestión de expedientes', page: 'pacientes', color: '#3b82f6' },
    { icon: Activity, label: 'Mastología', desc: 'Consultas BI-RADS / TNM', page: 'mastologia', color: '#8b5cf6' },
    { icon: Activity, label: 'Cirugía General', desc: 'ASA / Charlson / Operatorios', page: 'cirugia', color: '#ec4899' },
    { icon: Stethoscope, label: 'Ginecología y Obstetricia', desc: 'O-RADS / FIGO / Prenatal', page: 'ginecologia', color: '#f97316' },
    { icon: Image, label: 'PACS / Imágenes', desc: 'Visor OHIF DICOM', page: 'pacs', color: '#14b8a6' },
    { icon: FileText, label: 'Reportes', desc: 'Informes generados', page: 'reportes', color: '#f59e0b' },
    { icon: Calendar, label: 'Agenda', desc: 'Próximas citas', page: 'agenda', color: '#10b981' },
  ];

  return (
    <div style={{ maxWidth: 1000, margin: '0 auto' }}>
      <div style={{ marginBottom: '24px' }}>
        <h2 style={{ fontSize: '1.5rem', fontWeight: 800, color: 'var(--text-primary)' }}>
          Bienvenido, Dr. {usuario?.nombre}
        </h2>
        <p style={{ color: 'var(--text-secondary)', marginTop: '4px' }}>
          Panel de control clínico. Seleccione un módulo para comenzar.
        </p>
      </div>

      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))',
        gap: '16px',
      }}>
        {cards.map((c) => (
          <Card key={c.page} style={{ cursor: 'pointer' }} bodyStyle={{ padding: '20px' }}>
            <div style={{ display: 'flex', gap: '16px', alignItems: 'center' }} onClick={() => onNavigate(c.page)}>
              <div style={{
                padding: '12px',
                borderRadius: '12px',
                background: c.color + '20',
                color: c.color,
                display: 'flex',
              }}>
                <c.icon size={28} />
              </div>
              <div>
                <h3 style={{ fontWeight: 700, fontSize: '1rem', color: 'var(--text-primary)' }}>{c.label}</h3>
                <p style={{ color: 'var(--text-secondary)', fontSize: '0.8rem' }}>{c.desc}</p>
              </div>
            </div>
          </Card>
        ))}
      </div>

      <Card title="Resumen del Día" style={{ marginTop: '24px' }}>
        <div className="hce-grid-3" style={{ gap: '16px', textAlign: 'center' }}>
          <div>
            <div style={{ fontSize: '2rem', fontWeight: 800, color: 'var(--primary)' }}>0</div>
            <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Consultas Hoy</div>
          </div>
          <div>
            <div style={{ fontSize: '2rem', fontWeight: 800, color: 'var(--accent)' }}>0</div>
            <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Pacientes Nuevos</div>
          </div>
          <div>
            <div style={{ fontSize: '2rem', fontWeight: 800, color: '#f59e0b' }}>0</div>
            <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Estudios Pendientes</div>
          </div>
        </div>
      </Card>
    </div>
  );
};