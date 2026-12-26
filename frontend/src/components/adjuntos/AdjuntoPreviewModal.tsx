import React from 'react';
import type { AdjuntoConsulta } from '../../types';
import { AdjuntoCategoriaBadge } from './AdjuntoCategoriaBadge';
import { API_BASE, api } from '../../services/api';
import { X, Download } from 'lucide-react';

interface Props {
  adjunto: AdjuntoConsulta;
  onClose: () => void;
}

export const AdjuntoPreviewModal: React.FC<Props> = ({ adjunto, onClose }) => {
  const isImage = adjunto.mime_type.startsWith('image/');
  const isPDF = adjunto.mime_type === 'application/pdf';
  const token = api.getToken();
  const previewUrl = `${API_BASE}/adjuntos/${adjunto.id}/preview${token ? `?token=${token}` : ''}`;
  const downloadUrl = `${API_BASE}/adjuntos/${adjunto.id}${token ? `?token=${token}` : ''}`;

  return (
    <div style={{
      position: 'fixed', inset: 0, zIndex: 1000, display: 'flex', alignItems: 'center', justifyContent: 'center',
      background: 'rgba(0,0,0,0.6)', padding: '20px',
    }} onClick={onClose}>
      <div style={{
        background: 'var(--surface)', borderRadius: 'var(--radius-lg)', maxWidth: '90vw', maxHeight: '90vh',
        width: isPDF ? '90vw' : 'auto', overflow: 'auto', position: 'relative',
      }} onClick={e => e.stopPropagation()}>
        <div style={{
          display: 'flex', justifyContent: 'space-between', alignItems: 'center',
          padding: '14px 20px', borderBottom: '1px solid var(--border-color)',
        }}>
          <div>
            <div style={{ fontWeight: 700, fontSize: '0.9rem' }}>{adjunto.nombre_original}</div>
            <div style={{ display: 'flex', gap: '8px', alignItems: 'center', marginTop: '4px' }}>
              <AdjuntoCategoriaBadge categoria={adjunto.categoria} />
              <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                {(adjunto.tamano_bytes / 1024).toFixed(1)} KB
              </span>
            </div>
          </div>
          <div style={{ display: 'flex', gap: '8px' }}>
            <a href={downloadUrl} download={adjunto.nombre_original}
              style={{ padding: '8px', borderRadius: '6px', border: '1px solid var(--border-color)', color: 'var(--text-secondary)', display: 'flex', cursor: 'pointer' }}>
              <Download size={18} />
            </a>
            <button onClick={onClose} style={{ padding: '8px', borderRadius: '6px', border: 'none', background: 'transparent', cursor: 'pointer', color: 'var(--text-secondary)', display: 'flex' }}>
              <X size={18} />
            </button>
          </div>
        </div>
        <div style={{ padding: '20px', display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '200px' }}>
          {isImage ? (
            <img src={previewUrl} alt={adjunto.nombre_original}
              style={{ maxWidth: '100%', maxHeight: '70vh', objectFit: 'contain', borderRadius: 'var(--radius-md)' }} />
          ) : isPDF ? (
            <iframe src={previewUrl} title={adjunto.nombre_original}
              style={{ width: '100%', height: '70vh', border: 'none', borderRadius: 'var(--radius-md)' }} />
          ) : (
            <p style={{ color: 'var(--text-secondary)' }}>Vista previa no disponible para este tipo de archivo.</p>
          )}
        </div>
      </div>
    </div>
  );
};
