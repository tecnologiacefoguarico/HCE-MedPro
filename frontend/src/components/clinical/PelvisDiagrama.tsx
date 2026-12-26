// frontend/src/components/clinical/PelvisDiagrama.tsx
// Diagrama Pélvico Anatómico Interactivo de Alta Fidelidad para Ginecología y Obstetricia
// Proporciona visualización vectorial completa del aparato reproductor femenino con distinción anatómica,
// soporte de zoom por región, registro de hallazgos estructurados y asistencia de voz Whisper.

import React, { useState, useMemo } from 'react';
import { 
  Activity, 
  Trash2, 
  Plus, 
  Maximize2, 
  Layers, 
  CheckCircle2, 
  Sparkles,
  Search
} from 'lucide-react';
import { DictableField } from '../voice/DictableField';

export interface HallazgoPelvico {
  id: string;
  tipo: string;
  descripcion: string;
  localizacion: string;
  tamano_mm?: number;
  severidad?: 'Leve' | 'Moderado' | 'Severo' | string;
  fecha?: string;
}

export interface PelvisDiagramaProps {
  hallazgos: HallazgoPelvico[];
  onChange: (hallazgos: HallazgoPelvico[]) => void;
  readonly?: boolean;
}

type ModoVista = 'completa' | 'interna' | 'externa';

interface ZonaAnatomica {
  id: string;
  nombre: string;
  subtitulo: string;
  color: string;
  colorBorde: string;
  colorGradiente: [string, string];
  categoria: 'tracto_superior' | 'cuello_canal' | 'peritoneal' | 'externos';
  posicionPin: { x: number; y: number };
  presets: string[];
}

const ZONAS: ZonaAnatomica[] = [
  {
    id: 'anexo_der',
    nombre: 'Anexo Derecho',
    subtitulo: 'Ovario derecho, trompa de Falopio y fimbrias',
    color: '#06b6d4',
    colorBorde: '#0891b2',
    colorGradiente: ['#67e8f9', '#0891b2'],
    categoria: 'tracto_superior',
    posicionPin: { x: 215, y: 195 },
    presets: [
      'Quiste folicular simple',
      'Quiste complejo tabicado',
      'Endometrioma ovárico',
      'Masa anexial sólida',
      'Dolor anexial a la palpación',
      'Hidrosálpinx',
      'Ovario poliquístico'
    ]
  },
  {
    id: 'uterino',
    nombre: 'Cuerpo y Fondo Uterino',
    subtitulo: 'Miometrio, fondo y pared muscular uterina',
    color: '#e11d48',
    colorBorde: '#be123c',
    colorGradiente: ['#fb7185', '#be123c'],
    categoria: 'tracto_superior',
    posicionPin: { x: 400, y: 200 },
    presets: [
      'Mioma intramural',
      'Mioma subseroso',
      'Mioma submucoso',
      'Adenomiosis difusa',
      'Dolor/Hipersensibilidad uterina',
      'Útero aumentado de tamaño',
      'Hemorragia disfuncional'
    ]
  },
  {
    id: 'endometrio',
    nombre: 'Cavidad Endometrial',
    subtitulo: 'Línea y mucosa endometrial interna',
    color: '#f43f5e',
    colorBorde: '#e11d48',
    colorGradiente: ['#fecdd3', '#f43f5e'],
    categoria: 'tracto_superior',
    posicionPin: { x: 400, y: 155 },
    presets: [
      'Engrosamiento endometrial',
      'Pólipo endometrial',
      'Líquido intrauterino',
      'Sospecha de hiperplasia',
      'Sangrado postmenopáusico',
      'DIU normoinserto'
    ]
  },
  {
    id: 'anexo_izq',
    nombre: 'Anexo Izquierdo',
    subtitulo: 'Ovario izquierdo, trompa de Falopio y fimbrias',
    color: '#06b6d4',
    colorBorde: '#0891b2',
    colorGradiente: ['#67e8f9', '#0891b2'],
    categoria: 'tracto_superior',
    posicionPin: { x: 585, y: 195 },
    presets: [
      'Quiste folicular simple',
      'Quiste complejo tabicado',
      'Endometrioma ovárico',
      'Masa anexial sólida',
      'Dolor anexial a la palpación',
      'Hidrosálpinx',
      'Ovario poliquístico'
    ]
  },
  {
    id: 'fondo_saco',
    nombre: 'Fondo de Saco de Douglas',
    subtitulo: 'Fondo de saco rectouterino posterior',
    color: '#f59e0b',
    colorBorde: '#d97706',
    colorGradiente: ['#fde68a', '#d97706'],
    categoria: 'peritoneal',
    posicionPin: { x: 400, y: 260 },
    presets: [
      'Líquido libre escaso',
      'Líquido libre abundante',
      'Nódulo endometriósico profundo',
      'Fijación pélvica / adherencias',
      'Dolor exquisito a la palpación'
    ]
  },
  {
    id: 'cervix',
    nombre: 'Cuello Uterino (Cérvix)',
    subtitulo: 'Ectocérvix, orificio externo (OCE) y canal',
    color: '#c026d3',
    colorBorde: '#9333ea',
    colorGradiente: ['#f0abfc', '#9333ea'],
    categoria: 'cuello_canal',
    posicionPin: { x: 400, y: 312 },
    presets: [
      'Pólipo endocervical',
      'Ectropion / Eritema cervical',
      'Dolor a la movilización (Signo de Frenkel)',
      'Lesión exofítica sospechosa',
      'Úlcera / Erosión cervical',
      'Orificio cervical permeable',
      'Sangrado fácil al contacto'
    ]
  },
  {
    id: 'vagina',
    nombre: 'Canal Vaginal',
    subtitulo: 'Paredes vaginales anterior/posterior y fórnices',
    color: '#8b5cf6',
    colorBorde: '#6d28d9',
    colorGradiente: ['#c4b5fd', '#6d28d9'],
    categoria: 'cuello_canal',
    posicionPin: { x: 400, y: 380 },
    presets: [
      'Leucorrea blanquecina grumosa (candidiasis)',
      'Leucorrea fétida espumosa/amarillenta',
      'Eritema y quemazón vaginal',
      'Atrofia mucosa / Sequedad',
      'Pólipo o quiste vaginal',
      'Tabique vaginal longitudinal/transverso'
    ]
  },
  {
    id: 'genitales_ext',
    nombre: 'Genitales Externos / Vulva',
    subtitulo: 'Labios mayores, menores, introito y periné',
    color: '#ec4899',
    colorBorde: '#db2777',
    colorGradiente: ['#fbcfe8', '#db2777'],
    categoria: 'externos',
    posicionPin: { x: 400, y: 475 },
    presets: [
      'Condiloma acuminado / Lesión VPH',
      'Quiste de glándula de Bartholino',
      'Fisura / Desgarro en horquilla',
      'Eritema y prurito vulvar intenso',
      'Úlcera herpética o dolorosa',
      'Sospecha de liquen escleroso',
      'Hematoma o traumatismo vulvar'
    ]
  }
];

export const PelvisDiagrama: React.FC<PelvisDiagramaProps> = ({ hallazgos, onChange, readonly = false }) => {
  const [activoId, setActivoId] = useState<string | null>(null);
  const [hoverZonaId, setHoverZonaId] = useState<string | null>(null);
  const [modoVista, setModoVista] = useState<ModoVista>('completa');
  
  // Estados para nuevo hallazgo
  const [tipoPrompt, setTipoPrompt] = useState('');
  const [descPrompt, setDescPrompt] = useState('');
  const [tamanoMm, setTamanoMm] = useState<string>('');
  const [severidad, setSeveridad] = useState<'Leve' | 'Moderado' | 'Severo'>('Moderado');

  // Zona activa actual
  const zonaActiva = useMemo(() => ZONAS.find(z => z.id === activoId) || null, [activoId]);
  const zonaHover = useMemo(() => ZONAS.find(z => z.id === hoverZonaId) || null, [hoverZonaId]);

  // viewBox dinámico según el modo de vista seleccionado
  const viewBoxActual = useMemo(() => {
    switch (modoVista) {
      case 'interna':
        return '110 70 580 340';
      case 'externa':
        return '260 250 280 290';
      case 'completa':
      default:
        return '0 20 800 540';
    }
  }, [modoVista]);

  const hallazgosPorZona = (zonaId: string) => hallazgos.filter(h => h.localizacion === zonaId);

  const handleZonaClick = (zonaId: string) => {
    if (readonly) return;
    if (activoId === zonaId) {
      setActivoId(null);
    } else {
      setActivoId(zonaId);
      setTipoPrompt('');
      setDescPrompt('');
      setTamanoMm('');
      setSeveridad('Moderado');
    }
  };

  const handlePresetSelect = (preset: string) => {
    setTipoPrompt(preset);
    if (!descPrompt) {
      setDescPrompt(preset);
    }
  };

  const agregarHallazgo = () => {
    if (!activoId || !tipoPrompt.trim()) return;

    const nuevo: HallazgoPelvico = {
      id: `hall-${Date.now()}-${Math.random().toString(36).substr(2, 4)}`,
      tipo: tipoPrompt.trim(),
      descripcion: descPrompt.trim() || tipoPrompt.trim(),
      localizacion: activoId,
      tamano_mm: tamanoMm ? Number(tamanoMm) : undefined,
      severidad: severidad,
      fecha: new Date().toISOString()
    };

    onChange([...hallazgos, nuevo]);

    // Limpiar formulario pero mantener zona activa para agregar otro si se desea
    setTipoPrompt('');
    setDescPrompt('');
    setTamanoMm('');
  };

  const eliminarHallazgo = (id: string) => {
    if (readonly) return;
    onChange(hallazgos.filter(h => h.id !== id));
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
      
      {/* ── BARRA SUPERIOR: CONTROLES DE VISTA Y RESUMEN ── */}
      <div style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        flexWrap: 'wrap',
        gap: '12px',
        padding: '12px 18px',
        background: 'var(--surface)',
        borderRadius: 'var(--radius-lg)',
        border: '1px solid var(--border-color)',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <div style={{
            width: '34px',
            height: '34px',
            borderRadius: '8px',
            background: 'linear-gradient(135deg, #e11d48, #c026d3)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: 'white'
          }}>
            <Activity size={18} />
          </div>
          <div>
            <h4 style={{ margin: 0, fontSize: '0.95rem', fontWeight: 700, color: 'var(--text-primary)' }}>
              Diagrama Pélvico Anatómico Interactivo
            </h4>
            <p style={{ margin: 0, fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
              {readonly ? 'Modo de solo lectura' : 'Haga clic en una región anatómica para explorar o registrar hallazgos clínicos'}
            </p>
          </div>
        </div>

        {/* Selector de modo de enfoque / zoom */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', background: 'var(--bg-elevated)', padding: '4px', borderRadius: '10px', border: '1px solid var(--border-color)' }}>
          <button
            type="button"
            onClick={() => setModoVista('completa')}
            style={{
              padding: '6px 12px',
              borderRadius: '7px',
              border: 'none',
              background: modoVista === 'completa' ? 'var(--primary)' : 'transparent',
              color: modoVista === 'completa' ? 'white' : 'var(--text-secondary)',
              fontSize: '0.78rem',
              fontWeight: 600,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              transition: 'all 0.2s ease'
            }}
          >
            <Maximize2 size={13} /> Vista Completa
          </button>
          <button
            type="button"
            onClick={() => setModoVista('interna')}
            style={{
              padding: '6px 12px',
              borderRadius: '7px',
              border: 'none',
              background: modoVista === 'interna' ? 'var(--primary)' : 'transparent',
              color: modoVista === 'interna' ? 'white' : 'var(--text-secondary)',
              fontSize: '0.78rem',
              fontWeight: 600,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              transition: 'all 0.2s ease'
            }}
          >
            <Layers size={13} /> Pelvis Interna (Útero/Anexos)
          </button>
          <button
            type="button"
            onClick={() => setModoVista('externa')}
            style={{
              padding: '6px 12px',
              borderRadius: '7px',
              border: 'none',
              background: modoVista === 'externa' ? 'var(--primary)' : 'transparent',
              color: modoVista === 'externa' ? 'white' : 'var(--text-secondary)',
              fontSize: '0.78rem',
              fontWeight: 600,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              transition: 'all 0.2s ease'
            }}
          >
            <Search size={13} /> Genitales y Canal
          </button>
        </div>
      </div>

      {/* ── CUADRÍCULA PRINCIPAL: DIAGRAMA SVG (IZQ) Y PANEL DE EDICIÓN/HALLAZGOS (DER) ── */}
      <div className="hce-pelvis-grid">
        
        {/* COLUMNA IZQUIERDA: CANVAS VECTORIAL ANATÓMICO */}
        <div style={{
          position: 'relative',
          background: 'var(--bg-elevated)',
          borderRadius: 'var(--radius-lg)',
          border: '1px solid var(--border-color)',
          padding: '16px',
          boxShadow: '0 8px 30px rgba(0, 0, 0, 0.06)',
          overflow: 'hidden'
        }}>
          
          {/* Indicador de región en hover / seleccionada */}
          <div style={{
            position: 'absolute',
            top: '18px',
            left: '20px',
            zIndex: 10,
            background: 'rgba(var(--bg-elevated-rgb, 255, 255, 255), 0.85)',
            backdropFilter: 'blur(8px)',
            padding: '6px 14px',
            borderRadius: '20px',
            border: `1px solid ${zonaHover ? zonaHover.color : zonaActiva ? zonaActiva.color : 'var(--border-color)'}`,
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            transition: 'all 0.25s ease'
          }}>
            <span style={{
              width: '10px',
              height: '10px',
              borderRadius: '50%',
              backgroundColor: zonaHover ? zonaHover.color : zonaActiva ? zonaActiva.color : '#94a3b8'
            }} />
            <span style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-primary)' }}>
              {zonaHover ? zonaHover.nombre : zonaActiva ? zonaActiva.nombre : 'Pase el cursor o haga clic'}
            </span>
            {(zonaHover || zonaActiva) && (
              <span style={{
                fontSize: '0.7rem',
                padding: '1px 6px',
                borderRadius: '10px',
                background: 'rgba(244, 63, 94, 0.15)',
                color: '#e11d48',
                fontWeight: 600
              }}>
                {hallazgosPorZona((zonaHover || zonaActiva)!.id).length} hallazgos
              </span>
            )}
          </div>

          {/* SVG Vectorial Anatómico */}
          <svg
            viewBox={viewBoxActual}
            style={{
              width: '100%',
              height: 'auto',
              maxHeight: '520px',
              display: 'block',
              transition: 'viewBox 0.4s cubic-bezier(0.16, 1, 0.3, 1)'
            }}
          >
            <defs>
              {/* Cuadrícula milimétrica médica de fondo */}
              <pattern id="pelvis-grid" width="20" height="20" patternUnits="userSpaceOnUse">
                <path d="M 20 0 L 0 0 0 20" fill="none" stroke="currentColor" strokeWidth="0.5" opacity="0.07" />
              </pattern>

              {/* Filtro de resplandor para selección */}
              <filter id="glow-pelvis" x="-20%" y="-20%" width="140%" height="140%">
                <feGaussianBlur stdDeviation="5" result="coloredBlur" />
                <feMerge>
                  <feMergeNode in="coloredBlur" />
                  <feMergeNode in="SourceGraphic" />
                </feMerge>
              </filter>

              {/* Gradientes Anatómicos Dedicados */}
              <radialGradient id="grad-utero" cx="50%" cy="40%" r="60%">
                <stop offset="0%" stopColor="#f43f5e" stopOpacity="0.85" />
                <stop offset="70%" stopColor="#e11d48" stopOpacity="0.9" />
                <stop offset="100%" stopColor="#be123c" stopOpacity="0.95" />
              </radialGradient>

              <radialGradient id="grad-endometrio" cx="50%" cy="30%" r="70%">
                <stop offset="0%" stopColor="#fff1f2" stopOpacity="0.95" />
                <stop offset="50%" stopColor="#fda4af" stopOpacity="0.9" />
                <stop offset="100%" stopColor="#fb7185" stopOpacity="0.95" />
              </radialGradient>

              <linearGradient id="grad-anexo-der" x1="0%" y1="0%" x2="100%" y2="100%">
                <stop offset="0%" stopColor="#38bdf8" stopOpacity="0.8" />
                <stop offset="60%" stopColor="#06b6d4" stopOpacity="0.85" />
                <stop offset="100%" stopColor="#0284c7" stopOpacity="0.9" />
              </linearGradient>

              <linearGradient id="grad-anexo-izq" x1="100%" y1="0%" x2="0%" y2="100%">
                <stop offset="0%" stopColor="#38bdf8" stopOpacity="0.8" />
                <stop offset="60%" stopColor="#06b6d4" stopOpacity="0.85" />
                <stop offset="100%" stopColor="#0284c7" stopOpacity="0.9" />
              </linearGradient>

              <linearGradient id="grad-cervix" x1="0%" y1="0%" x2="0%" y2="100%">
                <stop offset="0%" stopColor="#e879f9" stopOpacity="0.85" />
                <stop offset="60%" stopColor="#c026d3" stopOpacity="0.9" />
                <stop offset="100%" stopColor="#9333ea" stopOpacity="0.95" />
              </linearGradient>

              <linearGradient id="grad-vagina" x1="0%" y1="0%" x2="0%" y2="100%">
                <stop offset="0%" stopColor="#c084fc" stopOpacity="0.85" />
                <stop offset="50%" stopColor="#8b5cf6" stopOpacity="0.9" />
                <stop offset="100%" stopColor="#6d28d9" stopOpacity="0.95" />
              </linearGradient>

              <radialGradient id="grad-douglas" cx="50%" cy="50%" r="50%">
                <stop offset="0%" stopColor="#fef3c7" stopOpacity="0.6" />
                <stop offset="60%" stopColor="#f59e0b" stopOpacity="0.65" />
                <stop offset="100%" stopColor="#d97706" stopOpacity="0.75" />
              </radialGradient>

              <radialGradient id="grad-vulva" cx="50%" cy="50%" r="50%">
                <stop offset="0%" stopColor="#fdf2f8" stopOpacity="0.9" />
                <stop offset="50%" stopColor="#f472b6" stopOpacity="0.85" />
                <stop offset="100%" stopColor="#db2777" stopOpacity="0.95" />
              </radialGradient>
            </defs>

            {/* Cuadrícula de fondo */}
            <rect x="0" y="0" width="800" height="560" fill="url(#pelvis-grid)" />

            {/* Referencias anatómicas óseas y ligamentosas de fondo */}
            <g opacity="0.3" stroke="currentColor" fill="none">
              {/* Crestas / Rebordes iliopúbicos pélvicos */}
              <path d="M 90 190 C 80 290, 130 380, 230 430" strokeWidth="1.5" strokeDasharray="4 4" />
              <path d="M 710 190 C 720 290, 670 380, 570 430" strokeWidth="1.5" strokeDasharray="4 4" />
              {/* Sínfisis / Espinas ciáticas */}
              <path d="M 320 440 C 370 460, 430 460, 480 440" strokeWidth="1.5" strokeDasharray="3 3" />
              {/* Ligamentos anchos bilaterales */}
              <path d="M 240 220 C 300 230, 320 270, 360 270" strokeWidth="1" strokeDasharray="2 3" />
              <path d="M 560 220 C 500 230, 480 270, 440 270" strokeWidth="1" strokeDasharray="2 3" />
            </g>

            {/* ── 1. FONDO DE SACO DE DOUGLAS (Retro-cervical / Cul-de-sac) ── */}
            <g
              onClick={() => handleZonaClick('fondo_saco')}
              onMouseEnter={() => setHoverZonaId('fondo_saco')}
              onMouseLeave={() => setHoverZonaId(null)}
              style={{ cursor: readonly ? 'default' : 'pointer' }}
            >
              <path
                d="M 310 260 C 310 225, 490 225, 490 260 C 510 305, 470 345, 400 355 C 330 345, 290 305, 310 260 Z"
                fill="url(#grad-douglas)"
                stroke={activoId === 'fondo_saco' ? '#d97706' : hoverZonaId === 'fondo_saco' ? '#f59e0b' : '#b45309'}
                strokeWidth={activoId === 'fondo_saco' ? 3 : hoverZonaId === 'fondo_saco' ? 2.5 : 1.5}
                strokeDasharray="4 3"
                filter={activoId === 'fondo_saco' ? 'url(#glow-pelvis)' : undefined}
                style={{ transition: 'all 0.2s ease' }}
              />
              <text x="400" y="248" textAnchor="middle" fill="#b45309" fontSize="10" fontWeight="700" letterSpacing="0.5">
                Fondo de Saco de Douglas
              </text>
            </g>

            {/* ── 2. ANEXO DERECHO (Trompa de Falopio y Ovario Derecho) ── */}
            <g
              onClick={() => handleZonaClick('anexo_der')}
              onMouseEnter={() => setHoverZonaId('anexo_der')}
              onMouseLeave={() => setHoverZonaId(null)}
              style={{ cursor: readonly ? 'default' : 'pointer' }}
            >
              {/* Trompa de Falopio Derecha (Arco y Fimbrias) */}
              <path
                d="M 330 138 C 270 100, 195 105, 155 145 C 130 170, 135 200, 170 230 C 185 242, 202 232, 206 220 C 210 208, 190 198, 175 182 C 165 168, 170 152, 190 138 C 220 120, 275 120, 325 145 Z"
                fill="url(#grad-anexo-der)"
                stroke={activoId === 'anexo_der' ? '#0891b2' : hoverZonaId === 'anexo_der' ? '#06b6d4' : '#0e7490'}
                strokeWidth={activoId === 'anexo_der' ? 3 : hoverZonaId === 'anexo_der' ? 2.5 : 1.5}
                filter={activoId === 'anexo_der' ? 'url(#glow-pelvis)' : undefined}
                style={{ transition: 'all 0.2s ease' }}
              />
              {/* Ligamento Utero-ovárico derecho */}
              <path d="M 335 155 C 290 175, 260 195, 235 200" stroke="#f43f5e" strokeWidth="2.5" strokeDasharray="3 3" fill="none" />
              {/* Ovario Derecho (Forma ovoide con folículos) */}
              <ellipse
                cx="215" cy="195" rx="34" ry="24"
                transform="rotate(-15 215 195)"
                fill="url(#grad-anexo-der)"
                stroke={activoId === 'anexo_der' ? '#0891b2' : '#0e7490'}
                strokeWidth={activoId === 'anexo_der' ? 3 : 2}
              />
              {/* Folículos ováricos sutiles */}
              <circle cx="205" cy="190" r="5" fill="#e0f2fe" opacity="0.6" />
              <circle cx="225" cy="198" r="6" fill="#bae6fd" opacity="0.6" />
              <circle cx="218" cy="184" r="4" fill="#e0f2fe" opacity="0.5" />
              <text x="215" y="235" textAnchor="middle" fill="#0891b2" fontSize="10.5" fontWeight="700">
                Anexo Der. (Ovario)
              </text>
            </g>

            {/* ── 3. ANEXO IZQUIERDO (Trompa de Falopio y Ovario Izquierdo) ── */}
            <g
              onClick={() => handleZonaClick('anexo_izq')}
              onMouseEnter={() => setHoverZonaId('anexo_izq')}
              onMouseLeave={() => setHoverZonaId(null)}
              style={{ cursor: readonly ? 'default' : 'pointer' }}
            >
              {/* Trompa de Falopio Izquierda (Arco y Fimbrias) */}
              <path
                d="M 470 138 C 530 100, 605 105, 645 145 C 670 170, 665 200, 630 230 C 615 242, 598 232, 594 220 C 590 208, 610 198, 625 182 C 635 168, 630 152, 610 138 C 580 120, 525 120, 475 145 Z"
                fill="url(#grad-anexo-izq)"
                stroke={activoId === 'anexo_izq' ? '#0891b2' : hoverZonaId === 'anexo_izq' ? '#06b6d4' : '#0e7490'}
                strokeWidth={activoId === 'anexo_izq' ? 3 : hoverZonaId === 'anexo_izq' ? 2.5 : 1.5}
                filter={activoId === 'anexo_izq' ? 'url(#glow-pelvis)' : undefined}
                style={{ transition: 'all 0.2s ease' }}
              />
              {/* Ligamento Utero-ovárico izquierdo */}
              <path d="M 465 155 C 510 175, 540 195, 565 200" stroke="#f43f5e" strokeWidth="2.5" strokeDasharray="3 3" fill="none" />
              {/* Ovario Izquierdo (Forma ovoide con folículos) */}
              <ellipse
                cx="585" cy="195" rx="34" ry="24"
                transform="rotate(15 585 195)"
                fill="url(#grad-anexo-izq)"
                stroke={activoId === 'anexo_izq' ? '#0891b2' : '#0e7490'}
                strokeWidth={activoId === 'anexo_izq' ? 3 : 2}
              />
              {/* Folículos ováricos sutiles */}
              <circle cx="595" cy="190" r="5" fill="#e0f2fe" opacity="0.6" />
              <circle cx="575" cy="198" r="6" fill="#bae6fd" opacity="0.6" />
              <circle cx="582" cy="184" r="4" fill="#e0f2fe" opacity="0.5" />
              <text x="585" y="235" textAnchor="middle" fill="#0891b2" fontSize="10.5" fontWeight="700">
                Anexo Izq. (Ovario)
              </text>
            </g>

            {/* ── 4. CUERPO Y FONDO UTERINO (Miometrio) ── */}
            <g
              onClick={() => handleZonaClick('uterino')}
              onMouseEnter={() => setHoverZonaId('uterino')}
              onMouseLeave={() => setHoverZonaId(null)}
              style={{ cursor: readonly ? 'default' : 'pointer' }}
            >
              {/* Silueta piriforme del miometrio uterino */}
              <path
                d="M 330 140 C 360 110, 440 110, 470 140 C 480 185, 450 235, 436 258 L 364 258 C 350 235, 320 185, 330 140 Z"
                fill="url(#grad-utero)"
                stroke={activoId === 'uterino' ? '#be123c' : hoverZonaId === 'uterino' ? '#f43f5e' : '#9f1239'}
                strokeWidth={activoId === 'uterino' ? 3.5 : hoverZonaId === 'uterino' ? 3 : 2}
                filter={activoId === 'uterino' ? 'url(#glow-pelvis)' : undefined}
                style={{ transition: 'all 0.2s ease' }}
              />
              <text x="400" y="228" textAnchor="middle" fill="white" fontSize="10" fontWeight="700" letterSpacing="0.4">
                Miometrio Uterino
              </text>
            </g>

            {/* ── 5. CAVIDAD ENDOMETRIAL (Interior del útero) ── */}
            <g
              onClick={(e) => {
                e.stopPropagation();
                handleZonaClick('endometrio');
              }}
              onMouseEnter={(e) => {
                e.stopPropagation();
                setHoverZonaId('endometrio');
              }}
              onMouseLeave={() => setHoverZonaId(null)}
              style={{ cursor: readonly ? 'default' : 'pointer' }}
            >
              <path
                d="M 360 148 C 380 138, 420 138, 440 148 C 442 178, 418 215, 412 245 L 388 245 C 382 215, 358 178, 360 148 Z"
                fill="url(#grad-endometrio)"
                stroke={activoId === 'endometrio' ? '#e11d48' : hoverZonaId === 'endometrio' ? '#f43f5e' : '#fda4af'}
                strokeWidth={activoId === 'endometrio' ? 3 : 1.5}
                filter={activoId === 'endometrio' ? 'url(#glow-pelvis)' : undefined}
                style={{ transition: 'all 0.2s ease' }}
              />
              <text x="400" y="175" textAnchor="middle" fill="#9f1239" fontSize="9.5" fontWeight="800">
                Cavidad Endometrial
              </text>
            </g>

            {/* ── 6. CUELLO UTERINO / CÉRVIX ── */}
            <g
              onClick={() => handleZonaClick('cervix')}
              onMouseEnter={() => setHoverZonaId('cervix')}
              onMouseLeave={() => setHoverZonaId(null)}
              style={{ cursor: readonly ? 'default' : 'pointer' }}
            >
              {/* Estructura cilíndrica del ectocérvix */}
              <path
                d="M 364 258 L 436 258 C 442 278, 444 300, 436 322 C 418 328, 382 328, 364 322 C 356 300, 358 278, 364 258 Z"
                fill="url(#grad-cervix)"
                stroke={activoId === 'cervix' ? '#9333ea' : hoverZonaId === 'cervix' ? '#c026d3' : '#7e22ce'}
                strokeWidth={activoId === 'cervix' ? 3 : hoverZonaId === 'cervix' ? 2.5 : 1.8}
                filter={activoId === 'cervix' ? 'url(#glow-pelvis)' : undefined}
                style={{ transition: 'all 0.2s ease' }}
              />
              {/* Canal endocervical interno */}
              <line x1="400" y1="262" x2="400" y2="314" stroke="#581c87" strokeWidth="2" strokeDasharray="2 1" />
              {/* Orificio Cervical Externo (OCE) */}
              <ellipse cx="400" cy="316" rx="9" ry="3.5" fill="#4a044e" stroke="#fae8ff" strokeWidth="1" />
              <text x="400" y="292" textAnchor="middle" fill="white" fontSize="9.5" fontWeight="700">
                Cérvix (OCE)
              </text>
            </g>

            {/* ── 7. CANAL VAGINAL ── */}
            <g
              onClick={() => handleZonaClick('vagina')}
              onMouseEnter={() => setHoverZonaId('vagina')}
              onMouseLeave={() => setHoverZonaId(null)}
              style={{ cursor: readonly ? 'default' : 'pointer' }}
            >
              {/* Silueta de paredes vaginales con fórnices laterales */}
              <path
                d="M 358 322 C 342 328, 348 355, 352 385 C 355 410, 358 428, 362 434 L 438 434 C 442 428, 445 410, 448 385 C 452 355, 458 328, 442 322 C 430 330, 370 330, 358 322 Z"
                fill="url(#grad-vagina)"
                stroke={activoId === 'vagina' ? '#6d28d9' : hoverZonaId === 'vagina' ? '#8b5cf6' : '#5b21b6'}
                strokeWidth={activoId === 'vagina' ? 3 : hoverZonaId === 'vagina' ? 2.5 : 1.8}
                filter={activoId === 'vagina' ? 'url(#glow-pelvis)' : undefined}
                style={{ transition: 'all 0.2s ease' }}
              />
              {/* Pliegues rugosos característicos de la mucosa (rugae vaginales) */}
              <path d="M 370 350 C 390 355, 410 355, 430 350" stroke="#e9d5ff" strokeWidth="1.2" fill="none" opacity="0.6" />
              <path d="M 368 375 C 390 380, 410 380, 432 375" stroke="#e9d5ff" strokeWidth="1.2" fill="none" opacity="0.6" />
              <path d="M 372 400 C 390 405, 410 405, 428 400" stroke="#e9d5ff" strokeWidth="1.2" fill="none" opacity="0.6" />
              <path d="M 374 420 C 390 424, 410 424, 426 420" stroke="#e9d5ff" strokeWidth="1.2" fill="none" opacity="0.5" />
              <text x="400" y="388" textAnchor="middle" fill="white" fontSize="10.5" fontWeight="700">
                Canal Vaginal
              </text>
            </g>

            {/* ── 8. GENITALES EXTERNOS / VULVA E INTROITO ── */}
            <g
              onClick={() => handleZonaClick('genitales_ext')}
              onMouseEnter={() => setHoverZonaId('genitales_ext')}
              onMouseLeave={() => setHoverZonaId(null)}
              style={{ cursor: readonly ? 'default' : 'pointer' }}
            >
              {/* Labios mayores externos */}
              <path
                d="M 350 434 C 330 458, 335 490, 365 514 C 385 524, 415 524, 435 514 C 465 490, 470 458, 450 434 Z"
                fill="url(#grad-vulva)"
                stroke={activoId === 'genitales_ext' ? '#db2777' : hoverZonaId === 'genitales_ext' ? '#ec4899' : '#be185d'}
                strokeWidth={activoId === 'genitales_ext' ? 3 : hoverZonaId === 'genitales_ext' ? 2.5 : 1.8}
                filter={activoId === 'genitales_ext' ? 'url(#glow-pelvis)' : undefined}
                style={{ transition: 'all 0.2s ease' }}
              />
              {/* Labios menores mediales */}
              <path
                d="M 370 442 C 362 462, 365 488, 385 500 C 395 504, 405 504, 415 500 C 435 488, 438 462, 430 442 Z"
                fill="#f472b6"
                stroke="#db2777"
                strokeWidth="1.2"
                opacity="0.8"
              />
              {/* Clítoris y prepucio clitoridiano */}
              <circle cx="400" cy="448" r="4.5" fill="#f43f5e" />
              <path d="M 393 446 C 397 441, 403 441, 407 446" stroke="#be123c" strokeWidth="1.5" fill="none" />
              {/* Meato urinario */}
              <ellipse cx="400" cy="460" rx="2.5" ry="1.5" fill="#9333ea" />
              {/* Introito vaginal */}
              <ellipse cx="400" cy="480" rx="14" ry="10" fill="#6d28d9" opacity="0.75" />
              {/* Horquilla y periné */}
              <line x1="400" y1="496" x2="400" y2="512" stroke="#db2777" strokeWidth="1.5" />
              <text x="400" y="534" textAnchor="middle" fill="#be185d" fontSize="10.5" fontWeight="700">
                Vulva e Introito
              </text>
            </g>

            {/* ── MARCADORES DE HALLAZGO (PINS PULSANTES SOBRE EL ÓRGANO) ── */}
            {ZONAS.map(z => {
              const numHallazgos = hallazgosPorZona(z.id).length;
              if (numHallazgos === 0) return null;
              const isZonaActiva = activoId === z.id;

              return (
                <g
                  key={`pin-${z.id}`}
                  transform={`translate(${z.posicionPin.x}, ${z.posicionPin.y})`}
                  onClick={(e) => {
                    e.stopPropagation();
                    handleZonaClick(z.id);
                  }}
                  style={{ cursor: 'pointer' }}
                >
                  {/* Anillo de pulso animado */}
                  <circle
                    r="14"
                    fill="none"
                    stroke={z.color}
                    strokeWidth="2"
                    opacity="0.75"
                  >
                    <animate
                      attributeName="r"
                      values="10;20;10"
                      dur="2.4s"
                      repeatCount="indefinite"
                    />
                    <animate
                      attributeName="opacity"
                      values="0.8;0;0.8"
                      dur="2.4s"
                      repeatCount="indefinite"
                    />
                  </circle>

                  {/* Cuerpo del Pin */}
                  <circle
                    r={isZonaActiva ? "13" : "11"}
                    fill={z.color}
                    stroke={isZonaActiva ? "#ffffff" : "rgba(255, 255, 255, 0.85)"}
                    strokeWidth={isZonaActiva ? "3" : "2"}
                    filter="drop-shadow(0 2px 4px rgba(0,0,0,0.3))"
                  />
                  
                  {/* Número de hallazgos */}
                  <text
                    x="0"
                    y="4"
                    textAnchor="middle"
                    fill="white"
                    fontSize="11"
                    fontWeight="800"
                  >
                    {numHallazgos}
                  </text>
                </g>
              );
            })}
          </svg>

          {/* LEYENDA ANATÓMICA INTERACTIVA INFERIOR */}
          <div style={{
            marginTop: '12px',
            paddingTop: '12px',
            borderTop: '1px solid var(--border-color)',
            display: 'flex',
            flexWrap: 'wrap',
            gap: '8px',
            justifyContent: 'center'
          }}>
            {ZONAS.map(z => {
              const count = hallazgosPorZona(z.id).length;
              const isSelected = activoId === z.id;
              return (
                <button
                  key={z.id}
                  type="button"
                  onClick={() => handleZonaClick(z.id)}
                  onMouseEnter={() => setHoverZonaId(z.id)}
                  onMouseLeave={() => setHoverZonaId(null)}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                    padding: '4px 10px',
                    borderRadius: '20px',
                    border: isSelected ? `2px solid ${z.color}` : '1px solid var(--border-color)',
                    background: isSelected ? `${z.color}22` : 'var(--surface)',
                    color: isSelected ? z.color : 'var(--text-secondary)',
                    fontSize: '0.74rem',
                    fontWeight: isSelected ? 700 : 500,
                    cursor: readonly ? 'default' : 'pointer',
                    transition: 'all 0.15s ease'
                  }}
                >
                  <span style={{ width: '8px', height: '8px', borderRadius: '50%', backgroundColor: z.color }} />
                  <span>{z.nombre}</span>
                  {count > 0 && (
                    <span style={{
                      padding: '1px 5px',
                      borderRadius: '8px',
                      background: z.color,
                      color: 'white',
                      fontSize: '0.68rem',
                      fontWeight: 700
                    }}>
                      {count}
                    </span>
                  )}
                </button>
              );
            })}
          </div>
        </div>

        {/* COLUMNA DERECHA: FORMULARIO DE CAPTURA RÁPIDA O LISTA DE HALLAZGOS */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          
          {/* PANEL DE REGISTRO (SI HAY ZONA ACTIVA) */}
          {zonaActiva && !readonly ? (
            <div style={{
              background: 'var(--bg-elevated)',
              borderRadius: 'var(--radius-lg)',
              border: `2px solid ${zonaActiva.color}`,
              padding: '20px',
              boxShadow: `0 8px 24px ${zonaActiva.color}22`,
              animation: 'fadeIn 0.25s ease-out'
            }}>
              
              {/* Cabecera del formulario con zona seleccionada */}
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <div style={{
                    width: '12px',
                    height: '12px',
                    borderRadius: '50%',
                    backgroundColor: zonaActiva.color,
                    boxShadow: `0 0 10px ${zonaActiva.color}`
                  }} />
                  <div>
                    <h4 style={{ margin: 0, fontSize: '1rem', fontWeight: 700, color: zonaActiva.color }}>
                      {zonaActiva.nombre}
                    </h4>
                    <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                      {zonaActiva.subtitulo}
                    </span>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => setActivoId(null)}
                  style={{
                    background: 'none',
                    border: 'none',
                    color: 'var(--text-secondary)',
                    cursor: 'pointer',
                    fontSize: '0.8rem',
                    fontWeight: 600
                  }}
                >
                  ✕ Cerrar
                </button>
              </div>

              {/* Presets clínicos rápidos recomendados para esta estructura */}
              <div style={{ marginBottom: '16px' }}>
                <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '8px' }}>
                  Sugerencias Clínicas (clic para seleccionar):
                </label>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                  {zonaActiva.presets.map(p => {
                    const isSelected = tipoPrompt === p;
                    return (
                      <button
                        key={p}
                        type="button"
                        onClick={() => handlePresetSelect(p)}
                        style={{
                          padding: '5px 10px',
                          borderRadius: '8px',
                          border: isSelected ? `1.5px solid ${zonaActiva.color}` : '1px solid var(--border-color)',
                          background: isSelected ? `${zonaActiva.color}20` : 'var(--surface)',
                          color: isSelected ? zonaActiva.color : 'var(--text-primary)',
                          fontSize: '0.75rem',
                          fontWeight: isSelected ? 700 : 500,
                          cursor: 'pointer',
                          transition: 'all 0.15s ease'
                        }}
                      >
                        {p}
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* Fila: Tipo de Hallazgo y Tamaño en mm */}
              <div style={{ display: 'grid', gridTemplateColumns: '1.4fr 1fr', gap: '12px', marginBottom: '14px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '4px' }}>
                    Tipo de Hallazgo *
                  </label>
                  <input
                    type="text"
                    value={tipoPrompt}
                    onChange={(e) => setTipoPrompt(e.target.value)}
                    placeholder="Ej. Mioma, Quiste, Lesión..."
                    style={{
                      width: '100%',
                      padding: '8px 12px',
                      borderRadius: '8px',
                      border: '1px solid var(--border-color)',
                      background: 'var(--surface)',
                      color: 'var(--text-primary)',
                      fontSize: '0.85rem'
                    }}
                  />
                </div>

                <div>
                  <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '4px' }}>
                    Tamaño estimado (mm)
                  </label>
                  <input
                    type="number"
                    min="1"
                    max="300"
                    value={tamanoMm}
                    onChange={(e) => setTamanoMm(e.target.value)}
                    placeholder="Ej. 25"
                    style={{
                      width: '100%',
                      padding: '8px 12px',
                      borderRadius: '8px',
                      border: '1px solid var(--border-color)',
                      background: 'var(--surface)',
                      color: 'var(--text-primary)',
                      fontSize: '0.85rem'
                    }}
                  />
                </div>
              </div>

              {/* Selector de Severidad */}
              <div style={{ marginBottom: '14px' }}>
                <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '6px' }}>
                  Severidad o Relevancia:
                </label>
                <div style={{ display: 'flex', gap: '8px' }}>
                  {(['Leve', 'Moderado', 'Severo'] as const).map(sev => {
                    const isSelected = severidad === sev;
                    const colorSev = sev === 'Leve' ? '#22c55e' : sev === 'Moderado' ? '#f59e0b' : '#ef4444';
                    return (
                      <button
                        key={sev}
                        type="button"
                        onClick={() => setSeveridad(sev)}
                        style={{
                          flex: 1,
                          padding: '6px 10px',
                          borderRadius: '8px',
                          border: isSelected ? `2px solid ${colorSev}` : '1px solid var(--border-color)',
                          background: isSelected ? `${colorSev}18` : 'var(--surface)',
                          color: isSelected ? colorSev : 'var(--text-secondary)',
                          fontSize: '0.78rem',
                          fontWeight: isSelected ? 700 : 500,
                          cursor: 'pointer'
                        }}
                      >
                        {sev}
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* Descripción detallada asistida por voz Whisper */}
              <div style={{ marginBottom: '16px' }}>
                <DictableField
                  label="Descripción Clínica / Hallazgo Dictable:"
                  value={descPrompt}
                  onChange={setDescPrompt}
                  placeholder="Detalles de movilidad, dolor, consistencia, vascularización o ecogenicidad..."
                  rows={2}
                />
              </div>

              {/* Botones de Acción */}
              <div style={{ display: 'flex', gap: '10px' }}>
                <button
                  type="button"
                  onClick={agregarHallazgo}
                  disabled={!tipoPrompt.trim()}
                  style={{
                    flex: 1,
                    padding: '10px 16px',
                    borderRadius: '8px',
                    border: 'none',
                    background: zonaActiva.color,
                    color: 'white',
                    fontWeight: 700,
                    fontSize: '0.85rem',
                    cursor: tipoPrompt.trim() ? 'pointer' : 'not-allowed',
                    opacity: tipoPrompt.trim() ? 1 : 0.6,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    gap: '8px',
                    boxShadow: `0 4px 12px ${zonaActiva.color}40`,
                    transition: 'all 0.2s ease'
                  }}
                >
                  <Plus size={16} /> Agregar Hallazgo
                </button>
                <button
                  type="button"
                  onClick={() => setActivoId(null)}
                  style={{
                    padding: '10px 14px',
                    borderRadius: '8px',
                    border: '1px solid var(--border-color)',
                    background: 'var(--surface)',
                    color: 'var(--text-secondary)',
                    fontSize: '0.85rem',
                    fontWeight: 600,
                    cursor: 'pointer'
                  }}
                >
                  Cancelar
                </button>
              </div>

            </div>
          ) : (
            /* BANNER CUANDO NO HAY ZONA SELECCIONADA */
            <div style={{
              background: 'var(--bg-elevated)',
              borderRadius: 'var(--radius-lg)',
              border: '1px dashed var(--border-color)',
              padding: '24px 18px',
              textAlign: 'center',
              color: 'var(--text-secondary)'
            }}>
              <div style={{
                width: '44px',
                height: '44px',
                borderRadius: '50%',
                background: 'rgba(244, 63, 94, 0.1)',
                color: '#e11d48',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                margin: '0 auto 12px'
              }}>
                <Sparkles size={22} />
              </div>
              <h5 style={{ margin: '0 0 6px', fontSize: '0.95rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                {readonly ? 'Examen Pélvico Registrado' : 'Seleccione una Estructura Anatómica'}
              </h5>
              <p style={{ margin: 0, fontSize: '0.8rem', lineHeight: '1.4' }}>
                {readonly 
                  ? 'Consulte los hallazgos registrados en el diagrama o en la lista inferior.'
                  : 'Haga clic sobre el Útero, Ovarios, Trompas, Cérvix, Vagina, Fondo de Saco o Vulva para registrar hallazgos específicos.'
                }
              </p>
            </div>
          )}

          {/* LISTA DE HALLAZGOS REGISTRADOS */}
          <div style={{
            background: 'var(--bg-elevated)',
            borderRadius: 'var(--radius-lg)',
            border: '1px solid var(--border-color)',
            padding: '18px',
            display: 'flex',
            flexDirection: 'column',
            gap: '12px'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <CheckCircle2 size={16} color="var(--primary)" />
                <h4 style={{ margin: 0, fontSize: '0.9rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                  Hallazgos Registrados ({hallazgos.length})
                </h4>
              </div>
              {hallazgos.length > 0 && !readonly && (
                <button
                  type="button"
                  onClick={() => onChange([])}
                  style={{
                    background: 'none',
                    border: 'none',
                    color: 'var(--danger)',
                    fontSize: '0.75rem',
                    fontWeight: 600,
                    cursor: 'pointer'
                  }}
                >
                  Limpiar todos
                </button>
              )}
            </div>

            {hallazgos.length === 0 ? (
              <div style={{ padding: '16px', textAlign: 'center', color: 'var(--text-secondary)', fontSize: '0.82rem' }}>
                No se han registrado hallazgos en este examen pélvico.
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', maxHeight: '380px', overflowY: 'auto' }}>
                {hallazgos.map((h) => {
                  const zona = ZONAS.find(z => z.id === h.localizacion);
                  const colorZona = zona ? zona.color : 'var(--primary)';
                  const sevColor = h.severidad === 'Leve' ? '#22c55e' : h.severidad === 'Severo' ? '#ef4444' : '#f59e0b';

                  return (
                    <div
                      key={h.id}
                      style={{
                        padding: '10px 14px',
                        borderRadius: '10px',
                        background: 'var(--surface)',
                        borderLeft: `4px solid ${colorZona}`,
                        borderTop: '1px solid var(--border-color)',
                        borderRight: '1px solid var(--border-color)',
                        borderBottom: '1px solid var(--border-color)',
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'start',
                        gap: '12px'
                      }}
                    >
                      <div style={{ flex: 1 }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap', marginBottom: '4px' }}>
                          <strong style={{ fontSize: '0.85rem', color: colorZona }}>
                            {h.tipo}
                          </strong>
                          <span style={{
                            fontSize: '0.7rem',
                            padding: '2px 8px',
                            borderRadius: '12px',
                            background: `${colorZona}18`,
                            color: colorZona,
                            fontWeight: 700
                          }}>
                            {zona ? zona.nombre : h.localizacion}
                          </span>
                          {h.tamano_mm && (
                            <span style={{
                              fontSize: '0.7rem',
                              padding: '2px 6px',
                              borderRadius: '6px',
                              background: 'var(--bg-elevated)',
                              color: 'var(--text-secondary)',
                              fontWeight: 600
                            }}>
                              {h.tamano_mm} mm
                            </span>
                          )}
                          {h.severidad && (
                            <span style={{
                              fontSize: '0.68rem',
                              padding: '1px 6px',
                              borderRadius: '6px',
                              background: `${sevColor}18`,
                              color: sevColor,
                              fontWeight: 700
                            }}>
                              {h.severidad}
                            </span>
                          )}
                        </div>
                        <p style={{ margin: 0, fontSize: '0.8rem', color: 'var(--text-primary)', lineHeight: '1.3' }}>
                          {h.descripcion}
                        </p>
                      </div>

                      {!readonly && (
                        <button
                          type="button"
                          onClick={() => eliminarHallazgo(h.id)}
                          title="Eliminar hallazgo"
                          style={{
                            background: 'none',
                            border: 'none',
                            color: 'var(--text-secondary)',
                            cursor: 'pointer',
                            padding: '4px',
                            borderRadius: '6px',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            transition: 'color 0.15s ease'
                          }}
                          onMouseEnter={(e) => e.currentTarget.style.color = 'var(--danger)'}
                          onMouseLeave={(e) => e.currentTarget.style.color = 'var(--text-secondary)'}
                        >
                          <Trash2 size={15} />
                        </button>
                      )}
                    </div>
                  );
                })}
              </div>
            )}

          </div>

        </div>

      </div>

    </div>
  );
};
