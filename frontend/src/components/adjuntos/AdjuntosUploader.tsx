import React, { useState, useRef } from 'react';
import { subirAdjuntoConsulta } from '../../services/api';
import type { AdjuntoConsulta, CategoriaAdjunto } from '../../types';
import { Upload, X } from 'lucide-react';

interface Props {
  idConsulta: string;
  especialidad: string;
  onAdjuntoSubido: (adjunto: AdjuntoConsulta) => void;
  soloLectura?: boolean;
}

const MIMES_PERMITIDOS = ['image/png', 'image/jpeg', 'image/webp', 'application/pdf'];

const CATEGORIA_POR_DEFECTO: Record<string, CategoriaAdjunto> = {
  Mastología: 'imagenologia',
  'Cirugía General': 'fotografia_clinica',
  'Ginecología y Obstetricia': 'ecografia',
};

export const AdjuntosUploader: React.FC<Props> = ({ idConsulta, especialidad, onAdjuntoSubido, soloLectura }) => {
  const [subiendo, setSubiendo] = useState(false);
  const [error, setError] = useState('');
  const [dragOver, setDragOver] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  const categoriaDefault = CATEGORIA_POR_DEFECTO[especialidad] || 'imagenologia';
  const [categoria, setCategoria] = useState<CategoriaAdjunto>(categoriaDefault);
  const [descripcion, setDescripcion] = useState('');

  const handleFile = async (file: File) => {
    setError('');
    if (!MIMES_PERMITIDOS.includes(file.type)) {
      setError(`Tipo de archivo no permitido: ${file.type}. Use PNG, JPEG, WebP o PDF.`);
      return;
    }
    if (file.size > 25 * 1024 * 1024) {
      setError('El archivo supera el límite de 25 MB.');
      return;
    }
    setSubiendo(true);
    try {
      const resp = await subirAdjuntoConsulta(idConsulta, file, categoria, descripcion || undefined);
      onAdjuntoSubido(resp as unknown as AdjuntoConsulta);
      setDescripcion('');
      if (fileRef.current) fileRef.current.value = '';
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Error al subir archivo');
    } finally {
      setSubiendo(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer.files[0];
    if (file) handleFile(file);
  };

  if (soloLectura) return null;

  return (
    <div>
      <div style={{ display: 'flex', gap: '8px', alignItems: 'center', marginBottom: '8px', flexWrap: 'wrap' }}>
        <select value={categoria} onChange={e => setCategoria(e.target.value as CategoriaAdjunto)} style={{
          padding: '6px 10px', borderRadius: '6px', border: '1px solid var(--border-color)',
          background: 'var(--bg-elevated)', color: 'var(--text-primary)', fontSize: '0.8rem',
        }}>
          <option value="imagenologia">Imagenología</option>
          <option value="fotografia_clinica">Foto Clínica</option>
          <option value="colposcopia">Colposcopia</option>
          <option value="ecografia">Ecografía</option>
          <option value="radiografia">Radiografía</option>
          <option value="documento">Documento</option>
          <option value="firma_consentimiento">Consentimiento</option>
          <option value="laboratorio">Laboratorio</option>
          <option value="otro">Otro</option>
        </select>
        <input type="text" value={descripcion} onChange={e => setDescripcion(e.target.value)}
          placeholder="Descripción opcional..." style={{
            flex: 1, minWidth: '150px', padding: '6px 10px', borderRadius: '6px',
            border: '1px solid var(--border-color)', background: 'var(--bg-elevated)',
            color: 'var(--text-primary)', fontSize: '0.8rem',
          }} />
      </div>

      <div
        onDragOver={e => { e.preventDefault(); setDragOver(true); }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
        onClick={() => fileRef.current?.click()}
        style={{
          border: `2px dashed ${dragOver ? 'var(--primary)' : 'var(--border-color)'}`,
          borderRadius: 'var(--radius-md)', padding: '24px', textAlign: 'center',
          cursor: 'pointer', background: dragOver ? 'var(--primary-light)' : 'var(--bg-elevated)',
          transition: 'var(--transition)',
        }}
      >
        <input ref={fileRef} type="file" hidden accept=".png,.jpg,.jpeg,.webp,.pdf"
          onChange={e => e.target.files?.[0] && handleFile(e.target.files[0])} />
        <Upload size={24} style={{ opacity: 0.4, marginBottom: '8px' }} />
        <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
          {subiendo ? 'Subiendo...' : 'Arrastre un archivo aquí o haga clic para explorar'}
        </p>
        <p style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '4px' }}>
          PNG, JPEG, WebP, PDF — Máx 25 MB
        </p>
      </div>

      {error && (
        <div style={{ marginTop: '8px', padding: '8px 12px', borderRadius: '6px', background: 'var(--danger-light)', border: '1px solid var(--danger)', color: 'var(--danger)', fontSize: '0.8rem', display: 'flex', gap: '6px', alignItems: 'center' }}>
          <X size={14} /> {error}
        </div>
      )}
    </div>
  );
};
