// frontend/src/components/clinical/Mastograma.tsx
// Mastograma Interactivo SVG basado en hce-clinical-mastologia skill
// Cuadrantes: CSE, CSI, CII, CIE, Retroareolar

import React, { useState } from 'react';
import type { MamaData, CuadranteData } from '../../types';
import { Card, Button } from '../ui';

interface Props {
  mamaDerecha: MamaData;
  mamaIzquierda: MamaData;
  onChange: (lateral: 'der' | 'izq', data: MamaData) => void;
  readonly?: boolean;
}

type CuadranteKey = 'CSE' | 'CSI' | 'CII' | 'CIE' | 'retroareolar';

const CUADRANTES_INFO: Record<CuadranteKey, {
  nombre: string;
  abrev: string;
  color: string;
  cx: number;
  cy: number;
}> = {
  CSE: { nombre: 'Cuadrante Superior Externo', abrev: 'CSE', color: '#3b82f6', cx: 65, cy: 105 },
  CSI: { nombre: 'Cuadrante Superior Interno', abrev: 'CSI', color: '#3b82f6', cx: 135, cy: 105 },
  CII: { nombre: 'Cuadrante Inferior Interno', abrev: 'CII', color: '#3b82f6', cx: 135, cy: 175 },
  CIE: { nombre: 'Cuadrante Inferior Externo', abrev: 'CIE', color: '#3b82f6', cx: 65, cy: 175 },
  retroareolar: { nombre: 'Región Retroareolar', abrev: 'RA', color: '#a855f7', cx: 100, cy: 140 },
};

interface MamaSvgProps {
  lateral: 'der' | 'izq';
  mama: MamaData;
  selected: CuadranteKey | null;
  onCuadranteClick: (k: CuadranteKey) => void;
}

const MamaSvg: React.FC<MamaSvgProps> = ({ lateral, mama, selected, onCuadranteClick }) => {
  const isSelected = (k: CuadranteKey) =>
    !!selected && mama.cuadrantes[k]?.tiene_hallazgo;

  return (
    <svg viewBox="0 0 200 240" width="100%" style={{ maxWidth: 240 }}>
      <g dangerouslySetInnerHTML={{ __html: `
        <defs>
          <radialGradient id="piel-grad-${lateral}" cx="50%" cy="50%">
            <stop offset="0%" stop-color="#fde7ea" />
            <stop offset="100%" stop-color="#f1c5cc" />
          </radialGradient>
        </defs>
      ` }} />

      <g>
        {/* Silueta de la mama */}
        <ellipse cx="100" cy="140" rx="80" ry="95" fill={`url(#piel-grad-${lateral})`} stroke="#a36b73" strokeWidth="1.5" />

        {/* Areola */}
        <circle cx="100" cy="140" r="18" fill="#c47884" opacity="0.7" />
        <circle cx="100" cy="140" r="3" fill="#4a1a22" />

        {/* Líneas divisorias de cuadrantes */}
        <line x1="100" y1="20"  x2="100" y2="260" stroke="#a36b73" strokeWidth="0.8" strokeDasharray="3,3" />
        <line x1="20"  y1="140" x2="180" y2="140" stroke="#a36b73" strokeWidth="0.8" strokeDasharray="3,3" />

        {/* Cuadrantes clicables */}
        {(Object.keys(CUADRANTES_INFO) as CuadranteKey[]).map((k) => {
          const c = CUADRANTES_INFO[k];
          const sel = isSelected(k);
          const cx = lateral === 'izq' ? 200 - c.cx : c.cx;
          
          return (
            <g key={k} onClick={() => onCuadranteClick(k)} style={{ cursor: 'pointer' }}>
              <ellipse
                cx={cx} cy={c.cy}
                rx="35" ry="35"
                fill={sel ? c.color : c.color + '30'}
                opacity={sel ? 0.55 : 0.3}
                stroke={selected === k ? c.color : 'transparent'}
                strokeWidth="1"
              />
              <text
                x={cx} y={c.cy + 4}
                textAnchor="middle"
                fontSize="11"
                fontWeight="700"
                fill={sel ? 'white' : c.color}
              >
                {c.abrev}
              </text>
              {sel && (
                <circle cx={cx + 22} cy={c.cy - 22} r="9"
                  fill={c.color} stroke="white" strokeWidth="1"
                />
              )}
            </g>
          );
        })}
      </g>

      <text x="100" y="232" textAnchor="middle" fontSize="11" fontWeight="700" fill="var(--text-secondary)">
        MAMA {lateral === 'der' ? 'DERECHA' : 'IZQUIERDA'}
      </text>
    </svg>
  );
};

const CuadranteEditor: React.FC<{
  nombre: string;
  data: CuadranteData | null;
  onChange: (d: CuadranteData | null) => void;
}> = ({ nombre, data, onChange }) => {
  if (!data) return null;
  const update = (patch: Partial<CuadranteData>) =>
    onChange({ ...data, ...patch });
  return (
    <div style={{ background: 'var(--bg-elevated)', borderRadius: 'var(--radius-md)', padding: '12px', marginTop: '8px' }}>
      <h4 style={{ fontWeight: 700, marginBottom: '8px', color: 'var(--primary)' }}>{nombre}</h4>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '8px', fontSize: '0.85rem' }}>
        <label>
          <span style={{ display: 'block', fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Tipo hallazgo principal</span>
          <select
            value={data.hallazgos[0]?.tipo || ''}
            onChange={(e) => update({
              hallazgos: e.target.value
                ? [{ ...(data.hallazgos[0] || { id: crypto.randomUUID(), tamano_cm: 0, dolor: 'Ausente', consistencia: 'Blanda', movilidad: 'Movil', fijacion: 'Libre', bordes: 'Regulares' }), tipo: e.target.value as any }]
                : [],
            })}
            style={{ width: '100%', padding: '6px', borderRadius: '6px', border: '1px solid var(--border-color)' }}
          >
            <option value="">Sin hallazgo</option>
            <option value="Nodulo">Nódulo</option>
            <option value="Quiste">Quiste</option>
            <option value="Masa">Masa</option>
            <option value="Calcificaciones">Calcificaciones</option>
            <option value="Distorsion arquitectural">Distorsión</option>
            <option value="Engrosamiento focal">Engrosamiento</option>
          </select>
        </label>
        {data.hallazgos[0] && (
          <label>
            <span style={{ display: 'block', fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Tamaño (cm)</span>
            <input
              type="number"
              step="0.1"
              min="0"
              value={data.hallazgos[0].tamano_cm}
              onChange={(e) => update({
                hallazgos: [{ ...data.hallazgos[0], tamano_cm: parseFloat(e.target.value) }],
              })}
              style={{ width: '100%', padding: '6px', borderRadius: '6px', border: '1px solid var(--border-color)' }}
            />
          </label>
        )}
      </div>
      <div style={{ marginTop: '10px' }}>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => onChange(null)}
        >
          ✕ Limpiar este cuadrante
        </Button>
      </div>
    </div>
  );
};

export const Mastograma: React.FC<Props> = ({ mamaDerecha, mamaIzquierda, onChange, readonly }) => {
  const [lateralSel, setLateralSel] = useState<'der' | 'izq'>('der');
  const [cuadranteSel, setCuadranteSel] = useState<CuadranteKey | null>(null);
  const mama = lateralSel === 'der' ? mamaDerecha : mamaIzquierda;

  const handleClick = (k: CuadranteKey) => {
    if (readonly) return;
    setCuadranteSel(k);
    const current = mama.cuadrantes[k];
    if (!current || !current.tiene_hallazgo) {
      const actualizado = {
        ...mama,
        cuadrantes: {
          ...mama.cuadrantes,
          [k]: { tiene_hallazgo: true, hallazgos: [] },
        },
      };
      onChange(lateralSel, actualizado);
    }
  };

  const handleCuadranteChange = (d: CuadranteData | null) => {
    const actualizado = {
      ...mama,
      cuadrantes: {
        ...mama.cuadrantes,
        [cuadranteSel!]: d,
      },
    };
    onChange(lateralSel, actualizado);
  };

  return (
    <Card title="Mastograma Interactivo" subtitle="Anotación gráfica por cuadrantes">
      <div style={{ display: 'flex', justifyContent: 'center', gap: '8px', marginBottom: '12px' }}>
        <Button
          variant={lateralSel === 'der' ? 'primary' : 'secondary'}
          size="sm"
          onClick={() => { setLateralSel('der'); setCuadranteSel(null); }}
        >
          Mama Derecha
        </Button>
        <Button
          variant={lateralSel === 'izq' ? 'primary' : 'secondary'}
          size="sm"
          onClick={() => { setLateralSel('izq'); setCuadranteSel(null); }}
        >
          Mama Izquierda
        </Button>
      </div>
      <div style={{ display: 'flex', justifyContent: 'center' }}>
        <MamaSvg
          lateral={lateralSel}
          mama={mama}
          selected={cuadranteSel}
          onCuadranteClick={handleClick}
        />
      </div>
      {cuadranteSel && (
        <CuadranteEditor
          nombre={CUADRANTES_INFO[cuadranteSel].nombre}
          data={mama.cuadrantes[cuadranteSel]}
          onChange={handleCuadranteChange}
        />
      )}
      
      {/* Campo Observación adicional para la mama seleccionada */}
      <div style={{ marginTop: '20px', borderTop: '1px solid var(--border-color)', paddingTop: '16px' }}>
        <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '6px' }}>
          Observación adicional ({lateralSel === 'der' ? 'Mama Derecha' : 'Mama Izquierda'})
        </label>
        <textarea
          disabled={readonly}
          value={mama.observacion_adicional || ''}
          onChange={(e) => {
            onChange(lateralSel, {
              ...mama,
              observacion_adicional: e.target.value,
            });
          }}
          placeholder={`Hallazgos o notas adicionales específicas de la mama ${lateralSel === 'der' ? 'derecha' : 'izquierda'}...`}
          rows={3}
          style={{
            width: '100%',
            padding: '10px 12px',
            borderRadius: '8px',
            border: '1px solid var(--border-color)',
            background: 'var(--bg-elevated)',
            color: 'var(--text-primary)',
            fontSize: '0.9rem',
            resize: 'vertical',
            fontFamily: 'inherit',
            boxSizing: 'border-box',
          }}
        />
      </div>

      <Leyenda />
    </Card>
  );
};

const Leyenda: React.FC = () => (
  <div style={{ marginTop: '12px', fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
    <strong>Leyenda:</strong> Haga clic en un cuadrante para anotar hallazgos.
    Los hallazgos se acumulan por mama y se envían al backend al guardar la consulta.
  </div>
);
