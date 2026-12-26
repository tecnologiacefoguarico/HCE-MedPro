---
name: hce-frontend-premium
description: >
  Skill de diseño y desarrollo frontend premium para el Sistema HCE Médico.
  Especializada en: React.js 18 + TypeScript con estándares médicos de UX/UI,
  diseño de formularios clínicos complejos, mastograma interactivo SVG,
  integración OHIF Viewer para DICOM, dashboard médico con métricas en tiempo real,
  sistema de componentes para historia clínica, paleta médica profesional (azul corporativo,
  blanco clínico, alertas BI-RADS codificadas por color), tipografía médica legible,
  dark mode para guardias nocturnas, y accesibilidad WCAG 2.1 AA.
  
  USAR SIEMPRE QUE se diseñe o implemente: interfaz del HCE, componentes React del sistema,
  formularios clínicos, mastograma SVG interactivo, visualización de datos médicos,
  dashboard de pacientes, integración PACS/OHIF, panel administrativo, o cualquier
  elemento visual del sistema médico. También activar para revisión de UX clínica.
---

# Skill Frontend Premium — HCE Médico

## Filosofía de Diseño Clínico

### Principios Médicos de UX
Un sistema médico no puede seguir tendencias de diseño arbitrarias. Cada decisión visual tiene implicaciones clínicas:

- **Jerarquía de urgencia**: Color rojo = urgente/peligroso, amarillo = atención, verde = normal. NO decorativo
- **Legibilidad crítica**: Tipografía ≥14px en datos clínicos. Nunca sacrificar legibilidad por estética
- **Fatiga cognitiva**: Médicos trabajan 12-18h. UI limpia, sin ruido visual innecesario
- **Flujo de trabajo**: Formularios optimizados para velocidad de captura, no para belleza
- **Confirmación destructiva**: Cualquier acción irreversible requiere modal de confirmación
- **Feedback inmediato**: Todo guardado debe confirmar visualmente en < 300ms

---

## Sistema de Diseño — Tokens HCE

```css
:root {
  /* ═══ PALETA MÉDICA PRINCIPAL ═══ */
  --hce-primary: #0066CC;          /* Azul médico institucional */
  --hce-primary-dark: #004C99;     /* Hover/active */
  --hce-primary-light: #3399FF;    /* Estados secundarios */
  --hce-primary-ultra: #E6F0FF;    /* Fondos primarios suaves */
  
  /* ═══ URGENCIA / BI-RADS COLORES ═══ */
  --hce-birads-0: #9333EA;         /* Morado - evaluación incompleta */
  --hce-birads-1-2: #16A34A;       /* Verde - benigno */
  --hce-birads-3: #D97706;         /* Ámbar - probablemente benigno */
  --hce-birads-4a: #EA580C;        /* Naranja - baja sospecha */
  --hce-birads-4b: #DC2626;        /* Rojo - sospecha intermedia */
  --hce-birads-4c: #991B1B;        /* Rojo oscuro - alta sospecha */
  --hce-birads-5: #7F1D1D;         /* Rojo profundo - malignidad */
  --hce-birads-6: #1F2937;         /* Gris oscuro - biopsia confirmada */
  
  /* ═══ SUPERFICIES (LIGHT MODE) ═══ */
  --hce-bg: #F8FAFC;               /* Fondo principal */
  --hce-surface: #FFFFFF;          /* Tarjetas y paneles */
  --hce-surface-2: #F1F5F9;        /* Superficies secundarias */
  --hce-surface-3: #E2E8F0;        /* Bordes y divisores */
  --hce-border: #CBD5E1;           /* Bordes de componentes */
  
  /* ═══ SUPERFICIES (DARK MODE — para guardias) ═══ */
  --hce-dark-bg: #0F172A;
  --hce-dark-surface: #1E293B;
  --hce-dark-surface-2: #334155;
  --hce-dark-border: #475569;
  
  /* ═══ TIPOGRAFÍA ═══ */
  --hce-font-ui: 'IBM Plex Sans', 'Source Sans Pro', system-ui, sans-serif;
  --hce-font-data: 'IBM Plex Mono', 'Roboto Mono', monospace;  /* Para datos clínicos */
  --hce-font-report: 'Lora', 'Georgia', serif;                  /* Para informes */
  
  /* ═══ ESCALA TIPOGRÁFICA CLÍNICA ═══ */
  --hce-text-xs: 0.75rem;     /* Notas al pie */
  --hce-text-sm: 0.875rem;    /* Etiquetas de campos */
  --hce-text-base: 1rem;      /* Contenido principal */
  --hce-text-lg: 1.125rem;    /* Títulos de sección */
  --hce-text-xl: 1.25rem;     /* Títulos de módulo */
  --hce-text-2xl: 1.5rem;     /* Títulos de página */
  --hce-text-name: 1.75rem;   /* Nombre del paciente */
  
  /* ═══ ESPACIADO ═══ */
  --hce-space-1: 0.25rem;
  --hce-space-2: 0.5rem;
  --hce-space-3: 0.75rem;
  --hce-space-4: 1rem;
  --hce-space-6: 1.5rem;
  --hce-space-8: 2rem;
  --hce-space-12: 3rem;
  
  /* ═══ RADIO Y SOMBRAS ═══ */
  --hce-radius-sm: 4px;
  --hce-radius-md: 8px;
  --hce-radius-lg: 12px;
  --hce-shadow-card: 0 1px 3px rgba(0,0,0,0.1), 0 1px 2px rgba(0,0,0,0.06);
  --hce-shadow-elevated: 0 4px 12px rgba(0,0,0,0.15);
  --hce-shadow-critical: 0 0 0 3px rgba(220,38,38,0.3);  /* Para alertas críticas */
  
  /* ═══ TRANSICIONES ═══ */
  --hce-transition: 150ms ease;
  --hce-transition-medium: 250ms ease;
}
```

---

## Arquitectura de Componentes React

### Estructura de carpetas
```
src/
├── components/
│   ├── ui/                     # Componentes base reutilizables
│   │   ├── Button/
│   │   ├── Input/
│   │   ├── Select/
│   │   ├── Modal/
│   │   ├── Badge/              # Badges BI-RADS con colores
│   │   ├── Alert/              # Alertas clínicas urgentes
│   │   ├── DataTable/
│   │   └── FormField/
│   ├── clinical/               # Componentes clínicos especializados
│   │   ├── Mastograma/         # Mastograma interactivo SVG
│   │   ├── BIRADSSelector/     # Selector con colores y conductas
│   │   ├── TNMInput/           # Input especializado TNM
│   │   ├── IHQForm/            # Formulario inmunohistoquímica
│   │   ├── ASASelector/        # Selector escala ASA
│   │   ├── CharlsonScore/      # Calculadora Charlson
│   │   ├── ExamenFisicoMama/   # Examen físico detallado
│   │   ├── ExamenAbdominal/    # Examen abdominal quirúrgico
│   │   └── ReportPreview/      # Preview del informe
│   ├── pacs/                   # Componentes PACS/DICOM
│   │   ├── StudyList/
│   │   ├── StudyAssociation/
│   │   └── OHIFEmbed/          # Iframe OHIF Viewer
│   └── layout/
│       ├── AppShell/
│       ├── Sidebar/
│       ├── PatientHeader/      # Header persistente con datos paciente
│       └── ConsultationTabs/
├── pages/
│   ├── Pacientes/
│   ├── ConsultaMastologia/
│   ├── ConsultaCirugia/
│   ├── PACS/
│   ├── Reportes/
│   └── Admin/
├── hooks/
│   ├── usePatient.ts
│   ├── useConsultation.ts
│   ├── useBIRADS.ts
│   └── usePACS.ts
├── stores/                     # Zustand state management
│   ├── authStore.ts
│   ├── patientStore.ts
│   └── consultationStore.ts
└── utils/
    ├── birads.ts
    ├── tnm.ts
    ├── charlson.ts
    └── reportGenerator.ts
```

---

## Componente: Mastograma Interactivo

```tsx
// components/clinical/Mastograma/index.tsx
import React, { useState, useRef } from 'react';
import type { MastogramaData, Hallazgo, BIRADSCategory } from '@/types/clinical';

interface MastogramaProps {
  data: MastogramaData;
  onChange: (data: MastogramaData) => void;
  readonly?: boolean;
  showBIRADS?: boolean;
  biradsDer?: BIRADSCategory;
  biradsIzq?: BIRADSCategory;
}

/**
 * Mastograma interactivo con representación anatómica SVG.
 * Permite registrar hallazgos por cuadrante con vinculación a DICOM.
 * 
 * MÉDICAMENTE CRÍTICO: Los colores siguen el código BI-RADS estándar.
 * Verde = benigno/bajo riesgo, Amarillo = vigilancia, Rojo = alta sospecha.
 */
export const Mastograma: React.FC<MastogramaProps> = ({
  data, onChange, readonly = false, biradsDer, biradsIzq
}) => {
  const [selectedCuadrante, setSelectedCuadrante] = useState<string | null>(null);
  const [modalOpen, setModalOpen] = useState(false);
  
  // Color de cuadrante basado en hallazgos
  const getCuadranteColor = (cuadrante: string, lado: 'der' | 'izq'): string => {
    const mama = lado === 'der' ? data.mama_derecha : data.mama_izquierda;
    const hallazgo = mama.cuadrantes[cuadrante as keyof typeof mama.cuadrantes];
    
    if (!hallazgo || !hallazgo.tiene_hallazgo) return 'transparent';
    
    const tieneAltoRiesgo = hallazgo.hallazgos.some(h => 
      ['Masa', 'Distorsión arquitectural', 'Calcificaciones'].includes(h.tipo) &&
      ['Irregulares', 'Espiculados'].includes(h.bordes)
    );
    
    if (tieneAltoRiesgo) return 'rgba(220, 38, 38, 0.35)';   // Rojo - sospechoso
    
    const tieneSemiRiesgo = hallazgo.hallazgos.some(h => h.tipo === 'Masa');
    if (tieneSemiRiesgo) return 'rgba(245, 158, 11, 0.35)'; // Ámbar - vigilancia
    
    return 'rgba(34, 197, 94, 0.35)'; // Verde - probablemente benigno
  };
  
  // BI-RADS badge color
  const getBIRADSColor = (birads?: BIRADSCategory): string => {
    const colores: Record<string, string> = {
      '0': 'var(--hce-birads-0)',
      '1': 'var(--hce-birads-1-2)',
      '2': 'var(--hce-birads-1-2)',
      '3': 'var(--hce-birads-3)',
      '4A': 'var(--hce-birads-4a)',
      '4B': 'var(--hce-birads-4b)',
      '4C': 'var(--hce-birads-4c)',
      '5': 'var(--hce-birads-5)',
      '6': 'var(--hce-birads-6)'
    };
    return birads ? colores[birads] || '#6B7280' : '#6B7280';
  };
  
  return (
    <div className="mastograma-container" style={{ fontFamily: 'var(--hce-font-ui)' }}>
      <div className="mastograma-header">
        <h3 style={{ fontSize: 'var(--hce-text-lg)', fontWeight: 600 }}>
          Mastograma Interactivo
        </h3>
        <span className="mastograma-instruccion" style={{ 
          fontSize: 'var(--hce-text-sm)', 
          color: '#64748B' 
        }}>
          {readonly ? 'Modo visualización' : 'Haga clic en el cuadrante para registrar hallazgos'}
        </span>
      </div>
      
      <div style={{ display: 'flex', gap: '3rem', justifyContent: 'center', padding: '1rem' }}>
        {/* Mama Derecha */}
        <MamaView
          lado="Derecha"
          data={data.mama_derecha}
          birads={biradsDer}
          biradsColor={getBIRADSColor(biradsDer)}
          getCuadranteColor={(c) => getCuadranteColor(c, 'der')}
          onCuadranteClick={readonly ? undefined : (c) => {
            setSelectedCuadrante(`der_${c}`);
            setModalOpen(true);
          }}
        />
        
        {/* Mama Izquierda */}
        <MamaView
          lado="Izquierda"
          data={data.mama_izquierda}
          birads={biradsIzq}
          biradsColor={getBIRADSColor(biradsIzq)}
          getCuadranteColor={(c) => getCuadranteColor(c, 'izq')}
          onCuadranteClick={readonly ? undefined : (c) => {
            setSelectedCuadrante(`izq_${c}`);
            setModalOpen(true);
          }}
        />
      </div>
      
      {/* Leyenda */}
      <div className="mastograma-leyenda" style={{
        display: 'flex', gap: '1rem', justifyContent: 'center',
        padding: '0.75rem', borderTop: '1px solid var(--hce-border)'
      }}>
        <LeyendaItem color="rgba(34, 197, 94, 0.35)" texto="Probablemente benigno" />
        <LeyendaItem color="rgba(245, 158, 11, 0.35)" texto="Requiere vigilancia" />
        <LeyendaItem color="rgba(220, 38, 38, 0.35)" texto="Alta sospecha" />
      </div>
      
      {/* Modal de registro de hallazgos */}
      {modalOpen && selectedCuadrante && (
        <HallazgoModal
          cuadrante={selectedCuadrante}
          onClose={() => { setModalOpen(false); setSelectedCuadrante(null); }}
          onSave={(hallazgo) => {
            // Actualizar data con nuevo hallazgo
            onChange(updateMastogramaData(data, selectedCuadrante, hallazgo));
            setModalOpen(false);
          }}
        />
      )}
    </div>
  );
};
```

---

## Componente: Badge BI-RADS

```tsx
// components/clinical/BIRADSSelector/index.tsx
interface BIRADSBadgeProps {
  categoria: string;
  showConducta?: boolean;
}

export const BIRADSBadge: React.FC<BIRADSBadgeProps> = ({ categoria, showConducta = true }) => {
  const colores: Record<string, { bg: string; text: string }> = {
    '0': { bg: '#F5F3FF', text: '#7C3AED' },
    '1': { bg: '#F0FDF4', text: '#15803D' },
    '2': { bg: '#F0FDF4', text: '#15803D' },
    '3': { bg: '#FFFBEB', text: '#B45309' },
    '4A': { bg: '#FFF7ED', text: '#C2410C' },
    '4B': { bg: '#FEF2F2', text: '#B91C1C' },
    '4C': { bg: '#FEF2F2', text: '#991B1B' },
    '5': { bg: '#FEF2F2', text: '#7F1D1D' },
    '6': { bg: '#F1F5F9', text: '#1E293B' }
  };
  
  const conductas: Record<string, string> = {
    '0': 'Evaluación incompleta',
    '1': 'Control anual',
    '2': 'Control anual',
    '3': 'Control en 6 meses',
    '4A': 'Biopsia recomendada',
    '4B': 'Biopsia obligatoria',
    '4C': 'Biopsia urgente',
    '5': 'Oncología urgente',
    '6': 'Tratamiento activo'
  };
  
  const style = colores[categoria] || { bg: '#F9FAFB', text: '#374151' };
  
  return (
    <div style={{ display: 'inline-flex', flexDirection: 'column', gap: '2px' }}>
      <span style={{
        backgroundColor: style.bg,
        color: style.text,
        padding: '3px 10px',
        borderRadius: '4px',
        fontSize: '13px',
        fontWeight: 700,
        border: `1.5px solid ${style.text}`,
        fontFamily: 'var(--hce-font-data)'
      }}>
        BI-RADS {categoria}
      </span>
      {showConducta && (
        <span style={{ fontSize: '11px', color: style.text, paddingLeft: '2px' }}>
          {conductas[categoria]}
        </span>
      )}
    </div>
  );
};
```

---

## Layout: Patient Header (Persistente)

```tsx
/**
 * Header que permanece visible en toda la consulta.
 * Muestra datos clave del paciente sin necesidad de buscarlos.
 * CRÍTICO: Evita errores de identidad del paciente.
 */
export const PatientHeader: React.FC<{ paciente: Paciente }> = ({ paciente }) => (
  <header style={{
    backgroundColor: 'var(--hce-primary)',
    color: 'white',
    padding: '0.75rem 1.5rem',
    display: 'flex',
    alignItems: 'center',
    gap: '2rem',
    position: 'sticky',
    top: 0,
    zIndex: 100,
    boxShadow: '0 2px 8px rgba(0,66,204,0.3)'
  }}>
    <div>
      <span style={{ fontSize: '0.75rem', opacity: 0.8 }}>PACIENTE</span>
      <div style={{ fontSize: '1.125rem', fontWeight: 700 }}>
        {paciente.apellidos.toUpperCase()}, {paciente.nombres}
      </div>
    </div>
    
    <Divider />
    <DataChip label="Exp." value={paciente.nro_expediente} />
    <DataChip label="Doc." value={`${paciente.tipo_documento} ${paciente.cedula_identidad}`} />
    <DataChip label="Edad" value={`${paciente.edad_calculada} años`} />
    <DataChip label="Sexo" value={paciente.sexo} />
    {paciente.grupo_sanguineo && (
      <DataChip 
        label="Sangre" 
        value={paciente.grupo_sanguineo}
        highlight={true}  // Siempre visible para emergencias
      />
    )}
    
    <span style={{ marginLeft: 'auto', fontSize: '0.75rem', opacity: 0.7 }}>
      Reg.: {format(paciente.fecha_registro, 'dd/MM/yyyy')}
    </span>
  </header>
);
```

---

## Reglas de Accesibilidad WCAG 2.1 AA

```css
/* Contraste mínimo para texto clínico */
.hce-text-primary { color: #0F172A; }      /* 19.5:1 sobre blanco */
.hce-text-secondary { color: #374151; }    /* 11.9:1 sobre blanco */
.hce-text-muted { color: #6B7280; }        /* 5.9:1 — mínimo WCAG AA */

/* Focus visible para navegación por teclado */
*:focus-visible {
  outline: 3px solid var(--hce-primary);
  outline-offset: 2px;
  border-radius: var(--hce-radius-sm);
}

/* Tamaños mínimos de toque (móvil/tablet) */
.hce-btn, .hce-input, .hce-select {
  min-height: 44px;   /* WCAG 2.5.8 - Target Size */
  min-width: 44px;
}

/* Reducción de movimiento */
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    transition-duration: 0.01ms !important;
  }
}
```

---

## Integración OHIF Viewer

```tsx
// components/pacs/OHIFEmbed/index.tsx
/**
 * Integración del visor DICOM OHIF dentro del HCE.
 * Permite visualización diagnóstica sin salir del expediente.
 */
export const OHIFEmbed: React.FC<{ studyUID: string; height?: string }> = ({
  studyUID,
  height = '600px'
}) => {
  const ohifBaseUrl = process.env.REACT_APP_OHIF_URL || 'http://localhost:3001';
  const viewerUrl = `${ohifBaseUrl}/viewer?StudyInstanceUIDs=${studyUID}`;
  
  return (
    <div style={{ 
      width: '100%', height,
      border: '1px solid var(--hce-border)',
      borderRadius: 'var(--hce-radius-md)',
      overflow: 'hidden',
      backgroundColor: '#000' // DICOM se ve sobre fondo negro
    }}>
      <iframe
        src={viewerUrl}
        width="100%"
        height="100%"
        title={`Visor DICOM - Estudio ${studyUID}`}
        style={{ border: 'none' }}
        sandbox="allow-scripts allow-same-origin allow-popups"
      />
    </div>
  );
};
```
