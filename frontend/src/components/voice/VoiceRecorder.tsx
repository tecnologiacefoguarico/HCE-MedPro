import React, { useState, useRef, useCallback, useEffect } from 'react';
import { useVoiceStore } from '../../stores/voiceStore';
import { Mic, Square, Loader2, CheckCircle, AlertCircle } from 'lucide-react';

interface Props {
  onTranscripcionCompleta?: (texto: string) => void;
  soloLectura?: boolean;
}

export const VoiceRecorder: React.FC<Props> = ({ onTranscripcionCompleta, soloLectura }) => {
  const { grabando, transcribiendo, resultado, error, setGrabando, transcribirAudio } = useVoiceStore();
  const mediaRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const startTimeRef = useRef<number>(0);
  const [tiempoGrabacion, setTiempoGrabacion] = useState(0);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
      if (mediaRef.current && mediaRef.current.state !== 'inactive') {
        mediaRef.current.stop();
      }
    };
  }, []);

  const iniciarGrabacion = useCallback(async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mimeType = MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
        ? 'audio/webm;codecs=opus'
        : 'audio/webm';
      const recorder = new MediaRecorder(stream, { mimeType });
      mediaRef.current = recorder;
      chunksRef.current = [];
      startTimeRef.current = Date.now();

      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };

      recorder.onstop = async () => {
        const blob = new Blob(chunksRef.current, { type: mimeType });
        stream.getTracks().forEach(t => t.stop());
        const data = await transcribirAudio(blob, mimeType);
        if (data?.texto && onTranscripcionCompleta) {
          onTranscripcionCompleta(data.texto);
        }
        setTiempoGrabacion(0);
      };

      recorder.start(1000);
      setGrabando(true);
      timerRef.current = setInterval(() => {
        setTiempoGrabacion(prev => prev + 1);
      }, 1000);
    } catch {
      useVoiceStore.setState({ error: 'No se pudo acceder al micrófono. Permita el acceso e intente nuevamente.' });
    }
  }, [setGrabando, transcribirAudio, onTranscripcionCompleta]);

  const detenerGrabacion = useCallback(() => {
    if (mediaRef.current && mediaRef.current.state !== 'inactive') {
      mediaRef.current.stop();
    }
    if (timerRef.current) clearInterval(timerRef.current);
    setGrabando(false);
  }, [setGrabando]);

  const formatearTiempo = (segundos: number) => {
    const m = Math.floor(segundos / 60);
    const s = segundos % 60;
    return `${m}:${s.toString().padStart(2, '0')}`;
  };

  if (soloLectura) return null;

  return (
    <div style={{
      background: 'var(--surface)', borderRadius: 'var(--radius-md)',
      border: '1px solid var(--border-color)', padding: '16px',
    }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '8px' }}>
        {grabando ? (
          <button onClick={detenerGrabacion} style={{
            width: '44px', height: '44px', borderRadius: '50%', border: 'none',
            background: 'var(--danger, #dc2626)', color: 'white', cursor: 'pointer',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
          }}>
            <Square size={18} />
          </button>
        ) : (
          <button onClick={iniciarGrabacion} disabled={transcribiendo} style={{
            width: '44px', height: '44px', borderRadius: '50%', border: 'none',
            background: transcribiendo ? 'var(--border-color)' : 'var(--primary)',
            color: 'white', cursor: transcribiendo ? 'not-allowed' : 'pointer',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            opacity: transcribiendo ? 0.6 : 1,
          }}>
            {transcribiendo ? <Loader2 size={18} className="spinner" /> : <Mic size={18} />}
          </button>
        )}
        <div style={{ flex: 1 }}>
          <p style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-primary)' }}>
            {grabando ? 'Grabando...' : transcribiendo ? 'Transcribiendo...' : 'Dictado por voz'}
          </p>
          <p style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
            {grabando ? formatearTiempo(tiempoGrabacion) : 'Toque el micrófono para iniciar'}
          </p>
        </div>
        {resultado && !grabando && (
          <CheckCircle size={18} style={{ color: 'var(--success, #16a34a)' }} />
        )}
      </div>

      {error && (
        <div style={{
          marginTop: '8px', padding: '8px 12px', borderRadius: '6px',
          background: 'var(--danger-light)', border: '1px solid var(--danger)',
          color: 'var(--danger)', fontSize: '0.8rem', display: 'flex', gap: '6px', alignItems: 'center',
        }}>
          <AlertCircle size={14} /> {error}
        </div>
      )}

      {resultado && resultado.texto && !grabando && (
        <div style={{
          marginTop: '8px', padding: '10px 12px', borderRadius: '6px',
          background: 'var(--bg)', border: '1px solid var(--border-color)',
          fontSize: '0.85rem', color: 'var(--text-primary)', maxHeight: '120px',
          overflowY: 'auto', lineHeight: 1.5,
        }}>
          {resultado.texto}
        </div>
      )}
    </div>
  );
};
