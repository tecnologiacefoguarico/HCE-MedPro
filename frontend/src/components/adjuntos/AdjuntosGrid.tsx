import React, { useState } from 'react';
import type { AdjuntoConsulta } from '../../types';
import { AdjuntoCategoriaBadge } from './AdjuntoCategoriaBadge';
import { AdjuntoPreviewModal } from './AdjuntoPreviewModal';
import { API_BASE, eliminarAdjunto, api } from '../../services/api';
import { Eye, Download, Trash2, FileText } from 'lucide-react';

interface Props {
  adjuntos: AdjuntoConsulta[];
  soloLectura?: boolean;
  onActualizar: () => void;
}

export const AdjuntosGrid: React.FC<Props> = ({ adjuntos, soloLectura, onActualizar }) => {
  const [previewId, setPreviewId] = useState<string | null>(null);
  const [eliminando, setEliminando] = useState<string | null>(null);

  const handleEliminar = async (id: string) => {
    if (!confirm('¿Eliminar este adjunto? (soft delete)')) return;
    setEliminando(id);
    try {
      await eliminarAdjunto(id);
      onActualizar();
    } catch (e: unknown) {
      alert(e instanceof Error ? e.message : 'Error al eliminar');
    } finally {
      setEliminando(null);
    }
  };

  const previewAdjunto = adjuntos.find(a => a.id === previewId);

  return (
    <div>
      {adjuntos.length === 0 ? (
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', padding: '12px 0' }}>
          No hay adjuntos en esta consulta.
        </p>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))', gap: '12px' }}>
          {adjuntos.filter(a => a.activo).map(adj => {
            const isImage = adj.mime_type.startsWith('image/');
            const token = api.getToken();
            const previewUrl = `${API_BASE}/adjuntos/${adj.id}/preview${token ? `?token=${token}` : ''}`;
            const downloadUrl = `${API_BASE}/adjuntos/${adj.id}${token ? `?token=${token}` : ''}`;
            return (
              <div key={adj.id} style={{
                border: '1px solid var(--border-color)', borderRadius: 'var(--radius-md)',
                overflow: 'hidden', background: 'var(--bg-elevated)',
              }}>
                <div style={{
                  height: '120px', display: 'flex', alignItems: 'center', justifyContent: 'center',
                  background: 'var(--surface)', cursor: 'pointer',
                }} onClick={() => setPreviewId(adj.id)}>
                  {isImage ? (
                    <img src={previewUrl} alt={adj.nombre_original}
                      style={{ maxWidth: '100%', maxHeight: '100%', objectFit: 'contain' }}
                      onError={(e) => { (e.target as HTMLImageElement).style.display = 'none'; }} />
                  ) : (
                    <FileText size={40} style={{ opacity: 0.3 }} />
                  )}
                </div>
                <div style={{ padding: '8px 10px' }}>
                  <div style={{ fontSize: '0.75rem', fontWeight: 600, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {adj.nombre_original}
                  </div>
                  <div style={{ marginTop: '4px' }}>
                    <AdjuntoCategoriaBadge categoria={adj.categoria} />
                  </div>
                  <div style={{ fontSize: '0.65rem', color: 'var(--text-secondary)', marginTop: '4px' }}>
                    {(adj.tamano_bytes / 1024).toFixed(1)} KB
                  </div>
                  <div style={{ display: 'flex', gap: '4px', marginTop: '6px' }}>
                    <button onClick={() => setPreviewId(adj.id)} title="Vista previa"
                      style={{ padding: '4px', borderRadius: '4px', border: '1px solid var(--border-color)', background: 'transparent', cursor: 'pointer', color: 'var(--text-secondary)', display: 'flex' }}>
                      <Eye size={14} />
                    </button>
                    <button onClick={() => window.open(downloadUrl, '_blank')} title="Descargar"
                      style={{ padding: '4px', borderRadius: '4px', border: '1px solid var(--border-color)', background: 'transparent', cursor: 'pointer', color: 'var(--text-secondary)', display: 'flex' }}>
                      <Download size={14} />
                    </button>
                    {!soloLectura && (
                      <button onClick={() => handleEliminar(adj.id)} disabled={eliminando === adj.id} title="Eliminar"
                        style={{ padding: '4px', borderRadius: '4px', border: '1px solid var(--danger)', background: 'transparent', cursor: 'pointer', color: 'var(--danger)', display: 'flex', marginLeft: 'auto' }}>
                        <Trash2 size={14} />
                      </button>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {previewAdjunto && (
        <AdjuntoPreviewModal
          adjunto={previewAdjunto}
          onClose={() => setPreviewId(null)}
        />
      )}
    </div>
  );
};
