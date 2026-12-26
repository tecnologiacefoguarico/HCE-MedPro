import React, { useState, useRef, useEffect, useCallback } from 'react';
import { Mic, Square, Loader2, X, Check, Volume2, AlertCircle } from 'lucide-react';
import { useVoiceStore } from '../../stores/voiceStore';

export interface DictableFieldProps {
  label?: string;
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  rows?: number;
  required?: boolean;
  disabled?: boolean;
  error?: string;
  hint?: string;
  insertMode?: 'append' | 'replace';
  especialidad?: string;
  style?: React.CSSProperties;
  className?: string;
}

function detectarEspecialidadRuta(): string {
  if (typeof window === 'undefined') return 'general';
  const path = window.location.pathname.toLowerCase();
  if (path.includes('mastologia')) return 'mastologia';
  if (path.includes('cirugia')) return 'cirugia';
  if (path.includes('ginecologia')) return 'ginecologia';
  return 'general';
}

export const DictableField: React.FC<DictableFieldProps> = ({
  label,
  value,
  onChange,
  placeholder = 'Escriba o presione el micrófono para dictar...',
  rows = 3,
  required = false,
  disabled = false,
  error,
  hint,
  insertMode = 'append',
  especialidad,
  style,
}) => {
  const { transcribirAudio } = useVoiceStore();

  const [grabando, setGrabando] = useState(false);
  const [transcribiendo, setTranscribiendo] = useState(false);
  const [tiempoSegundos, setTiempoSegundos] = useState(0);
  const [nivelAudio, setNivelAudio] = useState(0); // 0 a 100 para barras visuales
  const [mensajeEstado, setMensajeEstado] = useState<string | null>(null);
  const [localError, setLocalError] = useState<string | null>(null);
  const [recienInsertado, setRecienInsertado] = useState(false);

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioStreamRef = useRef<MediaStream | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const timerIntervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const audioContextRef = useRef<AudioContext | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const animFrameRef = useRef<number | null>(null);
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);

  // Limpieza al desmontar
  useEffect(() => {
    return () => {
      detenerRecursos();
    };
  }, []);

  const detenerRecursos = () => {
    if (timerIntervalRef.current) {
      clearInterval(timerIntervalRef.current);
      timerIntervalRef.current = null;
    }
    if (animFrameRef.current) {
      cancelAnimationFrame(animFrameRef.current);
      animFrameRef.current = null;
    }
    if (audioContextRef.current && audioContextRef.current.state !== 'closed') {
      audioContextRef.current.close().catch(() => {});
      audioContextRef.current = null;
    }
    if (audioStreamRef.current) {
      audioStreamRef.current.getTracks().forEach((t) => t.stop());
      audioStreamRef.current = null;
    }
  };

  // Medidor de volumen para feedback visual de voz
  const iniciarVisualizadorAudio = (stream: MediaStream) => {
    try {
      const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      if (!AudioCtx) return;
      const ctx = new AudioCtx();
      audioContextRef.current = ctx;
      const analyser = ctx.createAnalyser();
      analyser.fftSize = 64;
      analyserRef.current = analyser;

      const source = ctx.createMediaStreamSource(stream);
      source.connect(analyser);

      const bufferLength = analyser.frequencyBinCount;
      const dataArray = new Uint8Array(bufferLength);

      const updateVolume = () => {
        if (!analyserRef.current) return;
        analyserRef.current.getByteFrequencyData(dataArray);
        let sum = 0;
        for (let i = 0; i < bufferLength; i++) {
          sum += dataArray[i];
        }
        const average = sum / bufferLength;
        // Escalar 0..100
        const normalized = Math.min(100, Math.round((average / 128) * 100));
        setNivelAudio(normalized);
        animFrameRef.current = requestAnimationFrame(updateVolume);
      };

      updateVolume();
    } catch {
      // Ignorar si el navegador bloquea audio context
    }
  };

  const formatearTiempo = (seg: number) => {
    const m = Math.floor(seg / 60);
    const s = seg % 60;
    return `${m}:${s.toString().padStart(2, '0')}`;
  };

  const concatenarTexto = useCallback(
    (nuevoTexto: string) => {
      const textoLimpio = nuevoTexto.trim();
      if (!textoLimpio) return;

      if (insertMode === 'replace' || !value || !value.trim()) {
        onChange(textoLimpio);
      } else {
        const actual = value.trim();
        // Si termina en punto o salto de línea, capitalizar
        const separador = actual.endsWith('\n') ? '' : actual.endsWith('.') ? ' ' : '. ';
        const primeraLetraMayus = textoLimpio.charAt(0).toUpperCase() + textoLimpio.slice(1);
        onChange(`${actual}${separador}${primeraLetraMayus}`);
      }

      setRecienInsertado(true);
      setTimeout(() => setRecienInsertado(false), 3000);
    },
    [value, onChange, insertMode]
  );

  const iniciarGrabacion = async () => {
    setLocalError(null);
    setMensajeEstado(null);

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      });

      audioStreamRef.current = stream;
      audioChunksRef.current = [];

      const mimeType = MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
        ? 'audio/webm;codecs=opus'
        : MediaRecorder.isTypeSupported('audio/webm')
        ? 'audio/webm'
        : 'audio/wav';

      const recorder = new MediaRecorder(stream, { mimeType });
      mediaRecorderRef.current = recorder;

      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) {
          audioChunksRef.current.push(e.data);
        }
      };

      recorder.onstop = async () => {
        detenerRecursos();
        const chunks = audioChunksRef.current;
        if (chunks.length === 0) {
          setGrabando(false);
          return;
        }

        const audioBlob = new Blob(chunks, { type: mimeType });
        if (audioBlob.size < 1000) {
          // Audio demasiado corto
          setGrabando(false);
          setLocalError('Audio demasiado breve. Hable claramente al dictar.');
          return;
        }

        setGrabando(false);
        setTranscribiendo(true);
        setMensajeEstado('Transcribiendo con Whisper ASR...');

        try {
          const esp = especialidad || detectarEspecialidadRuta();
          const resultado = await transcribirAudio(audioBlob, mimeType, esp);
          if (resultado && resultado.texto && resultado.texto.trim()) {
            concatenarTexto(resultado.texto);
            setMensajeEstado('✓ Dictado agregado exitosamente');
            setTimeout(() => setMensajeEstado(null), 3000);
          } else {
            setLocalError('No se detectaron palabras legibles en el audio dictado.');
          }
        } catch (err: unknown) {
          const msg = err instanceof Error ? err.message : 'Error al procesar el audio';
          setLocalError(msg);
        } finally {
          setTranscribiendo(false);
          setNivelAudio(0);
        }
      };

      recorder.start(500); // emite chunks cada 500ms
      iniciarVisualizadorAudio(stream);

      setGrabando(true);
      setTiempoSegundos(0);
      timerIntervalRef.current = setInterval(() => {
        setTiempoSegundos((prev) => prev + 1);
      }, 1000);
    } catch (err: unknown) {
      detenerRecursos();
      setGrabando(false);
      setTranscribiendo(false);
      const msg =
        err instanceof Error && err.name === 'NotAllowedError'
          ? 'Permiso de micrófono denegado en el navegador.'
          : 'No se pudo acceder al micrófono para el dictado.';
      setLocalError(msg);
    }
  };

  const detenerGrabacion = () => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.stop();
    }
  };

  const cancelarGrabacion = () => {
    audioChunksRef.current = [];
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.stop();
    }
    detenerRecursos();
    setGrabando(false);
    setNivelAudio(0);
    setMensajeEstado(null);
  };

  const errorFinal = error || localError;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', width: '100%', ...style }}>
      {/* ── Encabezado: Label + Estado / Botón de Voz ── */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', minHeight: '26px' }}>
        {label ? (
          <label style={{ fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-secondary)' }}>
            {label} {required && <span style={{ color: 'var(--danger, #ef4444)' }}>*</span>}
          </label>
        ) : (
          <div />
        )}

        {/* ── Control de Dictado ── */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          {grabando ? (
            <div
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '8px',
                padding: '4px 10px',
                borderRadius: '999px',
                background: 'rgba(239, 68, 68, 0.12)',
                border: '1px solid rgba(239, 68, 68, 0.4)',
                fontSize: '0.78rem',
                color: 'var(--danger, #ef4444)',
                fontWeight: 600,
              }}
            >
              {/* Círculo pulsante */}
              <span
                style={{
                  width: '8px',
                  height: '8px',
                  borderRadius: '50%',
                  background: 'var(--danger, #ef4444)',
                  boxShadow: '0 0 8px rgba(239, 68, 68, 0.8)',
                  display: 'inline-block',
                }}
              />
              <span>{formatearTiempo(tiempoSegundos)}</span>

              {/* Mini ecualizador reactivo */}
              <div style={{ display: 'flex', alignItems: 'flex-end', gap: '2px', height: '14px', width: '22px' }}>
                <span
                  style={{
                    width: '3px',
                    height: `${Math.max(3, (nivelAudio * 0.14))}%`,
                    background: 'var(--danger, #ef4444)',
                    borderRadius: '1px',
                    transition: 'height 0.1s ease',
                  }}
                />
                <span
                  style={{
                    width: '3px',
                    height: `${Math.max(4, (nivelAudio * 0.22))}%`,
                    background: 'var(--danger, #ef4444)',
                    borderRadius: '1px',
                    transition: 'height 0.1s ease',
                  }}
                />
                <span
                  style={{
                    width: '3px',
                    height: `${Math.max(2, (nivelAudio * 0.16))}%`,
                    background: 'var(--danger, #ef4444)',
                    borderRadius: '1px',
                    transition: 'height 0.1s ease',
                  }}
                />
              </div>

              {/* Botón Stop / Confirmar */}
              <button
                type="button"
                onClick={detenerGrabacion}
                title="Detener y transcribir"
                style={{
                  background: 'var(--danger, #ef4444)',
                  color: '#fff',
                  border: 'none',
                  borderRadius: '4px',
                  padding: '3px 8px',
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '4px',
                  fontSize: '0.72rem',
                  fontWeight: 700,
                }}
              >
                <Square size={10} fill="#fff" />
                Listo
              </button>

              {/* Botón Cancelar */}
              <button
                type="button"
                onClick={cancelarGrabacion}
                title="Descartar dictado"
                style={{
                  background: 'transparent',
                  color: 'var(--text-secondary)',
                  border: 'none',
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  padding: '2px',
                }}
              >
                <X size={13} />
              </button>
            </div>
          ) : transcribiendo ? (
            <div
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '6px',
                padding: '4px 10px',
                borderRadius: '999px',
                background: 'rgba(59, 130, 246, 0.12)',
                border: '1px solid rgba(59, 130, 246, 0.3)',
                fontSize: '0.78rem',
                color: 'var(--primary, #3b82f6)',
                fontWeight: 600,
              }}
            >
              <Loader2 size={12} className="animate-spin" style={{ animation: 'spin 1s linear infinite' }} />
              <span>Transcribiendo...</span>
            </div>
          ) : (
            <button
              type="button"
              onClick={iniciarGrabacion}
              disabled={disabled}
              title="Dictar por voz con Whisper ASR"
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '5px',
                padding: '3px 9px',
                borderRadius: '6px',
                background: recienInsertado
                  ? 'rgba(34, 197, 94, 0.15)'
                  : 'var(--bg-elevated, rgba(255, 255, 255, 0.06))',
                border: `1px solid ${recienInsertado ? 'rgba(34, 197, 94, 0.4)' : 'var(--border-color, #334155)'}`,
                color: recienInsertado ? 'var(--success, #22c55e)' : 'var(--text-secondary, #94a3b8)',
                cursor: disabled ? 'not-allowed' : 'pointer',
                fontSize: '0.75rem',
                fontWeight: 600,
                transition: 'all 0.2s ease',
              }}
              onMouseEnter={(e) => {
                if (!disabled && !recienInsertado) {
                  e.currentTarget.style.color = 'var(--primary, #38bdf8)';
                  e.currentTarget.style.borderColor = 'var(--primary, #38bdf8)';
                  e.currentTarget.style.background = 'rgba(56, 189, 248, 0.1)';
                }
              }}
              onMouseLeave={(e) => {
                if (!disabled && !recienInsertado) {
                  e.currentTarget.style.color = 'var(--text-secondary, #94a3b8)';
                  e.currentTarget.style.borderColor = 'var(--border-color, #334155)';
                  e.currentTarget.style.background = 'var(--bg-elevated, rgba(255, 255, 255, 0.06))';
                }
              }}
            >
              {recienInsertado ? (
                <>
                  <Check size={12} color="var(--success, #22c55e)" />
                  <span>Añadido</span>
                </>
              ) : (
                <>
                  <Mic size={12} />
                  <span>Dictar</span>
                </>
              )}
            </button>
          )}
        </div>
      </div>

      {/* ── Contenedor Textarea ── */}
      <div
        style={{
          position: 'relative',
          borderRadius: 'var(--radius-md, 8px)',
          border: `1px solid ${
            grabando
              ? 'rgba(239, 68, 68, 0.6)'
              : errorFinal
              ? 'var(--danger, #ef4444)'
              : recienInsertado
              ? 'rgba(34, 197, 94, 0.5)'
              : 'var(--border-color, #334155)'
          }`,
          boxShadow: grabando
            ? '0 0 0 2px rgba(239, 68, 68, 0.2)'
            : recienInsertado
            ? '0 0 0 2px rgba(34, 197, 94, 0.15)'
            : 'none',
          background: 'var(--bg-elevated, #1e293b)',
          transition: 'all 0.25s ease',
        }}
      >
        <textarea
          ref={textareaRef}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={grabando ? 'Escuchando dictado con micrófono activado...' : placeholder}
          rows={rows}
          disabled={disabled}
          className="dictable-textarea"
          style={{
            width: '100%',
            padding: '10px 14px',
            border: 'none',
            outline: 'none',
            background: 'transparent',
            color: '#ffffff',
            caretColor: '#ffffff',
            fontSize: '0.92rem',
            lineHeight: 1.5,
            resize: 'vertical',
            fontFamily: 'inherit',
            boxSizing: 'border-box',
          }}
        />

        {/* Indicador de grabación en la esquina inferior */}
        {grabando && (
          <div
            style={{
              position: 'absolute',
              bottom: '8px',
              right: '12px',
              display: 'flex',
              alignItems: 'center',
              gap: '4px',
              fontSize: '0.7rem',
              color: 'var(--danger, #ef4444)',
              background: 'rgba(0, 0, 0, 0.6)',
              padding: '2px 8px',
              borderRadius: '12px',
              pointerEvents: 'none',
            }}
          >
            <Volume2 size={11} />
            <span>Hablando...</span>
          </div>
        )}
      </div>

      {/* ── Mensajes de Estado / Errores ── */}
      {mensajeEstado && !errorFinal && (
        <span style={{ fontSize: '0.74rem', color: 'var(--primary, #38bdf8)', display: 'flex', alignItems: 'center', gap: '4px' }}>
          {mensajeEstado}
        </span>
      )}

      {errorFinal && (
        <span style={{ fontSize: '0.74rem', color: 'var(--danger, #ef4444)', display: 'flex', alignItems: 'center', gap: '4px' }}>
          <AlertCircle size={12} />
          {errorFinal}
        </span>
      )}

      {hint && !errorFinal && (
        <span style={{ fontSize: '0.74rem', color: 'var(--text-secondary, #94a3b8)' }}>{hint}</span>
      )}
    </div>
  );
};

