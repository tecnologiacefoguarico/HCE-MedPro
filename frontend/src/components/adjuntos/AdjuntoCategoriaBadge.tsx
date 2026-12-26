import React from 'react';
import type { CategoriaAdjunto } from '../../types';

const COLORES: Record<CategoriaAdjunto, { bg: string; color: string; label: string }> = {
  imagenologia: { bg: '#3b82f620', color: '#3b82f6', label: 'Imagenología' },
  fotografia_clinica: { bg: '#8b5cf620', color: '#8b5cf6', label: 'Foto Clínica' },
  colposcopia: { bg: '#ec489920', color: '#ec4899', label: 'Colposcopia' },
  ecografia: { bg: '#14b8a620', color: '#14b8a6', label: 'Ecografía' },
  radiografia: { bg: '#f59e0b20', color: '#f59e0b', label: 'Radiografía' },
  documento: { bg: '#6366f120', color: '#6366f1', label: 'Documento' },
  firma_consentimiento: { bg: '#10b98120', color: '#10b981', label: 'Consentimiento' },
  laboratorio: { bg: '#ef444420', color: '#ef4444', label: 'Laboratorio' },
  otro: { bg: '#6b728020', color: '#6b7280', label: 'Otro' },
};

interface Props {
  categoria: CategoriaAdjunto;
}

export const AdjuntoCategoriaBadge: React.FC<Props> = ({ categoria }) => {
  const c = COLORES[categoria] || COLORES.otro;
  return (
    <span style={{
      display: 'inline-flex', alignItems: 'center', gap: '4px',
      padding: '2px 8px', borderRadius: '12px', fontSize: '0.7rem',
      fontWeight: 600, background: c.bg, color: c.color,
    }}>
      {c.label}
    </span>
  );
};
