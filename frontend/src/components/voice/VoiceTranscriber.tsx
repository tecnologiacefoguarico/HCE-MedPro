import React from 'react';
import { useVoiceStore } from '../../stores/voiceStore';
import { VoiceRecorder } from './VoiceRecorder';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';
import { Brain, FileText } from 'lucide-react';

interface Props {
  especialidad: string;
  onInsertarTexto?: (texto: string) => void;
  onInsertarCampos?: (campos: Record<string, unknown>) => void;
  soloLectura?: boolean;
  embedded?: boolean;
}

export const VoiceTranscriber: React.FC<Props> = ({
  especialidad,
  onInsertarTexto,
  onInsertarCampos,
  soloLectura,
  embedded,
}) => {
  const { resultado, camposExtraidos, extrayendo, extraerDatos } = useVoiceStore();

  const handleTranscripcion = (texto: string) => {
    onInsertarTexto?.(texto);
  };

  const handleExtraer = async () => {
    if (!resultado?.texto) return;
    await extraerDatos(resultado.texto, especialidad);
  };

  const handleInsertarCampos = () => {
    if (camposExtraidos) onInsertarCampos?.(camposExtraidos);
  };

  if (soloLectura) return null;

  const content = (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
      <VoiceRecorder onTranscripcionCompleta={handleTranscripcion} />

      {resultado && resultado.texto && (
        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
          {onInsertarTexto && (
            <Button variant="secondary" size="sm" leftIcon={<FileText size={14} />}
              onClick={() => onInsertarTexto(resultado.texto)}>
              Insertar texto
            </Button>
          )}
          {onInsertarCampos && (
            <Button variant="secondary" size="sm" leftIcon={<Brain size={14} />}
              onClick={handleExtraer} loading={extrayendo}>
              {extrayendo ? 'Extrayendo...' : 'Extraer datos'}
            </Button>
          )}
        </div>
      )}

      {camposExtraidos && Object.keys(camposExtraidos).length > 0 && (
        <Card title="Campos extraídos" actions={
          <Button size="sm" variant="ghost" onClick={handleInsertarCampos}>
            Insertar todo
          </Button>
        }>
          <pre style={{
            fontSize: '0.8rem', color: 'var(--text-secondary)',
            whiteSpace: 'pre-wrap', maxHeight: '200px', overflowY: 'auto',
          }}>
            {JSON.stringify(camposExtraidos, null, 2)}
          </pre>
        </Card>
      )}
    </div>
  );

  if (embedded) return content;

  return <Card title="Dictado por voz" subtitle="Transcripción con IA">{content}</Card>;
};
