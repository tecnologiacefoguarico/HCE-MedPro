// frontend/src/pages/ConsultaMastologiaPage.tsx
// Formulario clínico COMPLETO de Mastología (Enfoque Zen - Wizard Progresivo)
// Conectado a /api/v1/consultas/mastologia

import React, { useState, useMemo, useEffect } from 'react';
import { useParams, useNavigate, useSearchParams } from 'react-router-dom';
import { Button } from '../components/ui';
import { Mastograma } from '../components/clinical/Mastograma';
import { DictableField } from '../components/voice';
import { crearConsultaMastologia, obtenerConsultaMastologia, actualizarConsultaMastologia } from '../services/api';
import { useAuthStore } from '../stores/authStore';
import type { MamaData } from '../types';
import { CheckCircle, AlertTriangle, Check, ChevronRight, Loader2 } from 'lucide-react';

// ─── Constantes clínicas ─────────────────────────────────────────────────────
const mamaVacia: MamaData = {
  cuadrantes: { CSE: null, CSI: null, CII: null, CIE: null, retroareolar: null },
  piel: 'Normal',
  pezon: 'Normal',
  simetria: 'Simetrica',
  observacion_adicional: '',
};

const BIRADS_OPCIONES = [
  { value: '0', label: 'BI-RADS 0', desc: 'Evaluación incompleta', color: '#f59e0b' },
  { value: '1', label: 'BI-RADS 1', desc: 'Negativo', color: '#22c55e' },
  { value: '2', label: 'BI-RADS 2', desc: 'Hallazgos benignos', color: '#22c55e' },
  { value: '3', label: 'BI-RADS 3', desc: 'Probablemente benigno — control 6 meses', color: '#3b82f6' },
  { value: '4A', label: 'BI-RADS 4A', desc: 'Sospecha baja (2–10%)', color: '#ef4444' },
  { value: '4B', label: 'BI-RADS 4B', desc: 'Sospecha moderada (10–50%)', color: '#ef4444' },
  { value: '4C', label: 'BI-RADS 4C', desc: 'Sospecha alta (50–95%)', color: '#dc2626' },
  { value: '5', label: 'BI-RADS 5', desc: 'Altamente sugestivo de malignidad (>95%)', color: '#b91c1c' },
  { value: '6', label: 'BI-RADS 6', desc: 'Cáncer confirmado por biopsia', color: '#7f1d1d' },
];

const TNM_T = [
  { value: 'T0', label: 'T0 — Sin tumor primario identificado' },
  { value: 'Tis', label: 'Tis — Carcinoma in situ' },
  { value: 'T1mi', label: 'T1mi — Microinvasión ≤1 mm' },
  { value: 'T1a', label: 'T1a — >1 mm pero ≤5 mm' },
  { value: 'T1b', label: 'T1b — >5 mm pero ≤10 mm' },
  { value: 'T1c', label: 'T1c — >10 mm pero ≤20 mm' },
  { value: 'T2', label: 'T2 — >20 mm pero ≤50 mm' },
  { value: 'T3', label: 'T3 — >50 mm' },
  { value: 'T4a', label: 'T4a — Extensión a pared torácica' },
  { value: 'T4b', label: 'T4b — Edema / ulceración de piel' },
  { value: 'T4c', label: 'T4c — T4a + T4b' },
  { value: 'T4d', label: 'T4d — Carcinoma inflamatorio' },
];

const TNM_N = [
  { value: 'N0', label: 'N0 — Sin metástasis ganglionares' },
  { value: 'N1mi', label: 'N1mi — Micrometástasis' },
  { value: 'N1', label: 'N1 — Ganglios axilares ipsilaterales' },
  { value: 'N2a', label: 'N2a — Ganglios axilares fijos' },
  { value: 'N2b', label: 'N2b — Ganglios mamarios internos' },
  { value: 'N3a', label: 'N3a — Ganglios subclaviculares' },
  { value: 'N3b', label: 'N3b — Mamarios internos + axilares' },
  { value: 'N3c', label: 'N3c — Ganglios supraclaviculares' },
];

const TNM_M = [
  { value: 'M0', label: 'M0 — Sin metástasis a distancia' },
  { value: 'M1', label: 'M1 — Metástasis a distancia confirmada' },
];

function calcularEstadio(t: string, n: string, m: string): string {
  if (!t || !n || !m) return '';
  if (m === 'M1') return 'Estadio IV';
  if (t === 'Tis' && n === 'N0') return 'Estadio 0';
  const t1 = ['T1mi', 'T1a', 'T1b', 'T1c'];
  if (t1.includes(t) && n === 'N0') return 'Estadio IA';
  if ((t === 'T0' || t1.includes(t)) && n === 'N1mi') return 'Estadio IB';
  if ((t === 'T0' || t1.includes(t)) && n === 'N1') return 'Estadio IIA';
  if (t === 'T2' && n === 'N0') return 'Estadio IIA';
  if (t === 'T2' && n === 'N1') return 'Estadio IIB';
  if (t === 'T3' && n === 'N0') return 'Estadio IIB';
  if (t === 'T3' && ['N1', 'N2a', 'N2b'].includes(n)) return 'Estadio IIIA';
  if (t === 'T0' && ['N2a', 'N2b'].includes(n)) return 'Estadio IIIA';
  if (t1.includes(t) && ['N2a', 'N2b'].includes(n)) return 'Estadio IIIA';
  if (t === 'T2' && ['N2a', 'N2b'].includes(n)) return 'Estadio IIIA';
  if (t === 'T4') return 'Estadio IIIB';
  if (['N3a', 'N3b', 'N3c'].includes(n)) return 'Estadio IIIC';
  return 'No determinado';
}

function calcularSubtipo(re: string, rp: string, her2: string, ki67: number | ''): string {
  if (!re || !rp || !her2 || ki67 === '') return 'Pendiente';
  const rePos = re === 'Positivo';
  const rpPos = rp === 'Positivo';
  const her2Pos = her2 === '3+';
  const her2Equi = her2 === '2+';
  const ki = typeof ki67 === 'number' ? ki67 : 0;
  if (!rePos && !rpPos && !her2Pos && !her2Equi) return 'Triple Negativo';
  if (!rePos && !rpPos && (her2Pos || her2Equi)) return 'HER2 enriquecido';
  if ((rePos || rpPos) && (her2Pos || her2Equi)) return 'Luminal B HER2+';
  if ((rePos || rpPos) && !her2Pos && !her2Equi && ki >= 20) return 'Luminal B HER2-';
  return 'Luminal A';
}

// ─── Componente principal ─────────────────────────────────────────────────────
export const ConsultaMastologiaPage: React.FC = () => {
  const { idPaciente, idConsulta } = useParams<{ idPaciente: string; idConsulta?: string }>();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { usuario } = useAuthStore();

  const idConsultaEditar = idConsulta || searchParams.get('editar') || searchParams.get('idConsulta');
  const esModoEdicion = Boolean(idConsultaEditar);
  const [cargandoEdicion, setCargandoEdicion] = useState(false);

  // Wizard state
  const [activeStep, setActiveStep] = useState(1);
  const totalSteps = 3;

  // Base consulta
  const tipoInicial = searchParams.get('tipo') || 'Primera Vez';
  const [tipoConsulta, setTipoConsulta] = useState(tipoInicial);
  const [motivoConsulta, setMotivoConsulta] = useState('');
  const [enfermedadActual, setEnfermedadActual] = useState('');
  const [fechaConsulta, setFechaConsulta] = useState(new Date().toISOString().slice(0, 16));

  // Antecedentes gineco-obstétricos
  const [menarquia, setMenarquia] = useState<number | ''>('');
  const [gesta, setGesta] = useState<number | ''>('');
  const [para, setPara] = useState<number | ''>('');
  const [abortos, setAbortos] = useState<number | ''>('');
  const [cesareas, setCesareas] = useState<number | ''>('');
  const [menopausia, setMenopausia] = useState<boolean | null>(null);
  const [edadMenopausia, setEdadMenopausia] = useState<number | ''>('');
  const [lactancia, setLactancia] = useState<boolean | null>(null);
  const [mesesLactancia, setMesesLactancia] = useState<number | ''>('');
  const [anticonceptivos, setAnticonceptivos] = useState<boolean | null>(null);
  const [tipoAnticonceptivo, setTipoAnticonceptivo] = useState('');
  const [terapiaHormonal, setTerapiaHormonal] = useState<boolean | null>(null);
  // Antecedentes familiares oncológicos
  const [cancerMamaFamiliar, setCancerMamaFamiliar] = useState<boolean | null>(null);
  const [parentescoEdadCancerMama, setParentescoEdadCancerMama] = useState('');
  const [cancerOvarioPancreasProstataFamiliar, setCancerOvarioPancreasProstataFamiliar] = useState<boolean | null>(null);

  // Mastograma
  const [mamaDer, setMamaDer] = useState<MamaData>(mamaVacia);
  const [mamaIzq, setMamaIzq] = useState<MamaData>(mamaVacia);

  // Estudios Complementarios y Exámenes Especiales
  const [ecoMamario, setEcoMamario] = useState('');
  const [mamografia, setMamografia] = useState('');

  // BI-RADS
  const [biradsDer, setBiradsDer] = useState('');
  const [biradsIzq, setBiradsIzq] = useState('');
  const [justificacionBirads, setJustificacionBirads] = useState('');
  const [notaAdicionalBirads, setNotaAdicionalBirads] = useState('');

  // TNM
  const [tnmT, setTnmT] = useState('');
  const [tnmN, setTnmN] = useState('');
  const [tnmM, setTnmM] = useState('');

  // IHQ
  const [reResultado, setReResultado] = useState('');
  const [rePorcentaje, setRePorcentaje] = useState<number | ''>('');
  const [rpResultado, setRpResultado] = useState('');
  const [rpPorcentaje, setRpPorcentaje] = useState<number | ''>('');
  const [her2, setHer2] = useState('');
  const [her2Fish, setHer2Fish] = useState('');
  const [ki67, setKi67] = useState<number | ''>('');
  const [gradoHistologico, setGradoHistologico] = useState('');

  // Plan
  const [planManejo, setPlanManejo] = useState('');
  const [proximaCita, setProximaCita] = useState<number | ''>('');

  const [guardando, setGuardando] = useState(false);
  const [exito, setExito] = useState(false);
  const [error, setError] = useState('');

  const estadioClinico = useMemo(() => calcularEstadio(tnmT, tnmN, tnmM), [tnmT, tnmN, tnmM]);
  const subtipo = useMemo(() => calcularSubtipo(reResultado, rpResultado, her2, ki67), [reResultado, rpResultado, her2, ki67]);

  // Efecto para precargar datos en Modo Edición
  useEffect(() => {
    if (!idConsultaEditar) return;
    let activo = true;
    const cargarConsulta = async () => {
      setCargandoEdicion(true);
      setError('');
      try {
        const c: any = await obtenerConsultaMastologia(idConsultaEditar);
        if (!activo) return;
        if (c.tipo_consulta) setTipoConsulta(c.tipo_consulta);
        if (c.motivo_consulta) setMotivoConsulta(c.motivo_consulta);
        if (c.enfermedad_actual) setEnfermedadActual(c.enfermedad_actual);
        if (c.fecha_consulta) setFechaConsulta(new Date(c.fecha_consulta).toISOString().slice(0, 16));

        if (c.menarquia !== undefined && c.menarquia !== null) setMenarquia(c.menarquia);
        if (c.gesta !== undefined && c.gesta !== null) setGesta(c.gesta);
        if (c.para !== undefined && c.para !== null) setPara(c.para);
        if (c.abortos !== undefined && c.abortos !== null) setAbortos(c.abortos);
        if (c.cesareas !== undefined && c.cesareas !== null) setCesareas(c.cesareas);
        if (c.menopausia !== undefined && c.menopausia !== null) setMenopausia(c.menopausia);
        if (c.edad_menopausia !== undefined && c.edad_menopausia !== null) setEdadMenopausia(c.edad_menopausia);
        if (c.lactancia !== undefined && c.lactancia !== null) setLactancia(c.lactancia);
        if (c.meses_lactancia !== undefined && c.meses_lactancia !== null) setMesesLactancia(c.meses_lactancia);
        if (c.uso_anticonceptivos !== undefined && c.uso_anticonceptivos !== null) setAnticonceptivos(c.uso_anticonceptivos);
        if (c.tipo_anticonceptivo) setTipoAnticonceptivo(c.tipo_anticonceptivo);
        if (c.terapia_hormonal !== undefined && c.terapia_hormonal !== null) setTerapiaHormonal(c.terapia_hormonal);

        if (c.cancer_mama_familiar !== undefined && c.cancer_mama_familiar !== null) setCancerMamaFamiliar(c.cancer_mama_familiar);
        if (c.parentesco_edad_cancer_mama) setParentescoEdadCancerMama(c.parentesco_edad_cancer_mama);
        if (c.cancer_ovario_pancreas_prostata_familiar !== undefined && c.cancer_ovario_pancreas_prostata_familiar !== null) {
          setCancerOvarioPancreasProstataFamiliar(c.cancer_ovario_pancreas_prostata_familiar);
        }

        if (c.mastograma_data?.mama_derecha) {
          setMamaDer({ ...mamaVacia, ...c.mastograma_data.mama_derecha });
        }
        if (c.mastograma_data?.mama_izquierda) {
          setMamaIzq({ ...mamaVacia, ...c.mastograma_data.mama_izquierda });
        }

        if (c.eco_mamario) setEcoMamario(c.eco_mamario);
        if (c.mamografia) setMamografia(c.mamografia);

        if (c.birads_derecha) setBiradsDer(c.birads_derecha);
        if (c.birads_izquierda) setBiradsIzq(c.birads_izquierda);
        if (c.justificacion_birads) setJustificacionBirads(c.justificacion_birads);
        if (c.nota_adicional_birads) setNotaAdicionalBirads(c.nota_adicional_birads);

        if (c.tnm_t) setTnmT(c.tnm_t);
        if (c.tnm_n) setTnmN(c.tnm_n);
        if (c.tnm_m) setTnmM(c.tnm_m);

        if (c.inmunohistoquimica) {
          const ihq = c.inmunohistoquimica;
          if (ihq.receptor_estrogeno?.resultado) setReResultado(ihq.receptor_estrogeno.resultado);
          if (ihq.receptor_estrogeno?.porcentaje !== undefined && ihq.receptor_estrogeno?.porcentaje !== null) {
            setRePorcentaje(ihq.receptor_estrogeno.porcentaje);
          }
          if (ihq.receptor_progesterona?.resultado) setRpResultado(ihq.receptor_progesterona.resultado);
          if (ihq.receptor_progesterona?.porcentaje !== undefined && ihq.receptor_progesterona?.porcentaje !== null) {
            setRpPorcentaje(ihq.receptor_progesterona.porcentaje);
          }
          if (ihq.her2_neu?.resultado) setHer2(ihq.her2_neu.resultado);
          if (ihq.her2_neu?.fish) setHer2Fish(ihq.her2_neu.fish);
          if (ihq.ki67 !== undefined && ihq.ki67 !== null) setKi67(ihq.ki67);
          if (ihq.grado_histologico) setGradoHistologico(ihq.grado_histologico);
        }

        if (c.plan_manejo) setPlanManejo(c.plan_manejo);
        if (c.proxima_cita_dias !== undefined && c.proxima_cita_dias !== null) setProximaCita(c.proxima_cita_dias);
      } catch (err: any) {
        if (!activo) return;
        setError(err.message || 'Error al cargar la consulta previa');
      } finally {
        if (activo) setCargandoEdicion(false);
      }
    };

    cargarConsulta();
    return () => { activo = false; };
  }, [idConsultaEditar]);

  const conductaBirads = useMemo(() => {
    const vals = [biradsDer, biradsIzq].filter(Boolean);
    if (!vals.length) return '';
    if (vals.some(b => ['4C', '5'].includes(b))) return '🚨 Evaluación oncológica URGENTE — Biopsia inmediata';
    if (vals.some(b => ['4A', '4B'].includes(b))) return '⚠️ Biopsia percutánea recomendada';
    if (vals.includes('6')) return '🔴 Cáncer confirmado';
    if (vals.includes('3')) return '📅 Control en 6 meses';
    return '✅ Control anual';
  }, [biradsDer, biradsIzq]);

  const requiereConfirmacion = [biradsDer, biradsIzq].some(b => ['4A', '4B', '4C', '5', '6'].includes(b));

  const nextStep = () => {
    if (activeStep < totalSteps) setActiveStep(s => s + 1);
  };

  const handleGuardar = async () => {
    setError('');
    if (!idPaciente) return setError('ID no encontrado');
    if (!motivoConsulta.trim() || motivoConsulta.length < 10) return setError('Motivo de consulta inválido (mín. 10 chars).');
    if (requiereConfirmacion && !justificacionBirads.trim()) return setError('BI-RADS 4A+ requiere justificación.');

    setGuardando(true);
    try {
      const payload: Record<string, unknown> = {
        id_paciente: idPaciente, fecha_consulta: new Date(fechaConsulta).toISOString(),
        especialidad: 'Mastología', tipo_consulta: tipoConsulta, motivo_consulta: motivoConsulta,
        ...(enfermedadActual && { enfermedad_actual: enfermedadActual }),
        ...(menarquia !== '' && { menarquia }), ...(gesta !== '' && { gesta }), ...(para !== '' && { para }),
        ...(abortos !== '' && { abortos }), ...(cesareas !== '' && { cesareas }),
        ...(menopausia !== null && { menopausia }), ...(edadMenopausia !== '' && { edad_menopausia: edadMenopausia }),
        ...(lactancia !== null && { lactancia }), ...(mesesLactancia !== '' && { meses_lactancia: mesesLactancia }),
        ...(anticonceptivos !== null && { uso_anticonceptivos: anticonceptivos }),
        ...(tipoAnticonceptivo && { tipo_anticonceptivo: tipoAnticonceptivo }),
        ...(terapiaHormonal !== null && { terapia_hormonal: terapiaHormonal }),
        ...(cancerMamaFamiliar !== null && { cancer_mama_familiar: cancerMamaFamiliar }),
        ...(parentescoEdadCancerMama && { parentesco_edad_cancer_mama: parentescoEdadCancerMama }),
        ...(cancerOvarioPancreasProstataFamiliar !== null && { cancer_ovario_pancreas_prostata_familiar: cancerOvarioPancreasProstataFamiliar }),
        mastograma_data: { mama_derecha: mamaDer, mama_izquierda: mamaIzq },
        ...(ecoMamario && { eco_mamario: ecoMamario }),
        ...(mamografia && { mamografia }),
        ...(biradsDer && { birads_derecha: biradsDer }), ...(biradsIzq && { birads_izquierda: biradsIzq }),
        ...(justificacionBirads && { justificacion_birads: justificacionBirads }),
        ...(notaAdicionalBirads && { nota_adicional_birads: notaAdicionalBirads }),
        ...(tnmT && { tnm_t: tnmT }), ...(tnmN && { tnm_n: tnmN }), ...(tnmM && { tnm_m: tnmM }),
        ...(estadioClinico && { estadio_clinico: estadioClinico }),
        ...(reResultado && {
          inmunohistoquimica: {
            receptor_estrogeno: { resultado: reResultado, ...(rePorcentaje !== '' && { porcentaje: rePorcentaje }) },
            receptor_progesterona: { resultado: rpResultado, ...(rpPorcentaje !== '' && { porcentaje: rpPorcentaje }) },
            her2_neu: { resultado: her2, ...(her2Fish && { fish: her2Fish }) },
            ki67: ki67 !== '' ? ki67 : null, grado_histologico: gradoHistologico || null, subtipo_molecular_calculado: subtipo,
          }
        }),
        ...(planManejo && { plan_manejo: planManejo }),
        ...(proximaCita !== '' && { proxima_cita_dias: proximaCita }),
      };

      if (esModoEdicion && idConsultaEditar) {
        await actualizarConsultaMastologia(idConsultaEditar, payload);
        setExito(true);
        setTimeout(() => navigate(`/pacientes/${idPaciente}/consultas/mastologia/${idConsultaEditar}`), 1500);
      } else {
        await crearConsultaMastologia(payload);
        setExito(true);
        setTimeout(() => navigate(`/pacientes/${idPaciente}`), 2000);
      }
    } catch (e: any) {
      setError(e.message || 'Error al guardar');
    } finally {
      setGuardando(false);
    }
  };

  if (cargandoEdicion) {
    return (
      <div style={{ textAlign: 'center', padding: '100px 20px', color: 'var(--text-secondary)' }}>
        <Loader2 size={40} className="spin" style={{ margin: '0 auto 16px', color: 'var(--primary)', animation: 'spin 1s linear infinite' }} />
        <p style={{ fontSize: '1.1rem', fontWeight: 600 }}>Cargando datos de la consulta para edición...</p>
      </div>
    );
  }

  if (exito) {
    return (
      <div style={{ maxWidth: 600, margin: '100px auto', textAlign: 'center', animation: 'fadeIn 0.5s ease-out' }}>
        <CheckCircle size={80} color="var(--success)" style={{ marginBottom: '24px', opacity: 0.9 }} />
        <h2 style={{ fontSize: '2rem', fontWeight: 800, marginBottom: '12px' }}>
          {esModoEdicion ? 'Consulta Actualizada' : 'Consulta Guardada'}
        </h2>
        <p style={{ color: 'var(--text-secondary)', fontSize: '1.1rem' }}>
          {esModoEdicion ? 'Redirigiendo a la consulta...' : 'Redirigiendo al expediente...'}
        </p>
      </div>
    );
  }

  const steps = [
    { id: 1, title: 'Motivo & Antecedentes', desc: 'Datos generales y gineco-obstétricos' },
    { id: 2, title: 'Examen Físico', desc: 'Mastograma interactivo' },
    { id: 3, title: 'Estadificación & Plan', desc: 'BI-RADS, TNM, IHQ, Plan de Manejo' },
  ];

  return (
    <div className="hce-wizard-layout">
      
      {/* ── Sidebar Navigation (Zen Wizard) ── */}
      <div className="hce-wizard-sidebar">
        <div className="hce-wizard-sticky">
          <Button variant="ghost" onClick={() => navigate(-1)} style={{ marginBottom: '24px', paddingLeft: 0 }}>
            ← Volver al paciente
          </Button>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
            <h2 style={{ fontSize: '1.4rem', fontWeight: 800, margin: 0 }}>Mastología</h2>
            {esModoEdicion && (
              <span style={{ fontSize: '0.75rem', padding: '2px 8px', borderRadius: '6px', background: 'var(--primary-light)', color: 'var(--primary)', fontWeight: 700 }}>
                Editar
              </span>
            )}
          </div>
          {esModoEdicion && (
            <p style={{ color: 'var(--text-secondary)', fontSize: '0.8rem', marginBottom: '20px' }}>
              Modificando consulta previa
            </p>
          )}
          
          <div className="hce-wizard-steps">
            {steps.map(step => (
              <button
                key={step.id}
                onClick={() => setActiveStep(step.id)}
                style={{
                  textAlign: 'left',
                  padding: '16px',
                  borderRadius: '16px',
                  background: activeStep === step.id ? 'var(--primary-light)' : 'transparent',
                  border: activeStep === step.id ? '1px solid var(--primary)' : '1px solid transparent',
                  cursor: 'pointer',
                  transition: 'all 0.2s ease',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '12px'
                }}
              >
                <div style={{ 
                  width: '28px', height: '28px', borderRadius: '50%', 
                  background: activeStep > step.id ? 'var(--success)' : activeStep === step.id ? 'var(--primary)' : 'var(--bg-elevated)',
                  color: (activeStep >= step.id) ? 'white' : 'var(--text-secondary)',
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  fontWeight: 700, fontSize: '0.85rem'
                }}>
                  {activeStep > step.id ? <Check size={16} /> : step.id}
                </div>
                <div>
                  <div style={{ fontWeight: 700, color: activeStep === step.id ? 'var(--primary)' : 'var(--text-primary)' }}>
                    {step.title}
                  </div>
                  <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>{step.desc}</div>
                </div>
              </button>
            ))}
          </div>

          <div className="hce-wizard-medico" style={{ marginTop: '48px', padding: '16px', borderRadius: '16px', background: 'var(--bg-elevated)' }}>
             <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginBottom: '8px' }}>Médico Activo:</p>
             <p style={{ fontWeight: 600 }}>{usuario?.nombre} {usuario?.apellido}</p>
          </div>
        </div>
      </div>

      {/* ── Main Content Area ── */}
      <div className="hce-wizard-main">
        
        {error && (
          <div style={{ marginBottom: '24px', padding: '16px', borderRadius: '12px', background: 'var(--danger-light)', border: '1px solid var(--danger)', color: 'var(--danger)', display: 'flex', gap: '12px', alignItems: 'center', fontWeight: 600 }}>
            <AlertTriangle size={20} /> {error}
          </div>
        )}

        {/* STEP 1: Motivo y Antecedentes */}
        <div style={{ display: activeStep === 1 ? 'block' : 'none', animation: 'fadeIn 0.3s ease-out' }}>
          <h3 style={stepHeader}>Motivo de Consulta</h3>
          <div className="hce-grid-2" style={{ marginBottom: '20px' }}>
            <div>
              <label style={lbl}>Tipo</label>
              <select value={tipoConsulta} onChange={e => setTipoConsulta(e.target.value)} style={sel}>
                {['Primera Vez', 'Control', 'Urgencia', 'Seguimiento', 'Preoperatorio', 'Postoperatorio'].map(t => <option key={t} value={t}>{t}</option>)}
              </select>
            </div>
            <div>
              <label style={lbl}>Fecha</label>
              <input type="datetime-local" value={fechaConsulta} onChange={e => setFechaConsulta(e.target.value)} style={inp} />
            </div>
          </div>
          <div style={{ marginBottom: '32px' }}>
            <DictableField
              label="Motivo Detallado"
              required
              value={motivoConsulta}
              onChange={setMotivoConsulta}
              placeholder="Descripción clínica del motivo de consulta..."
              rows={4}
            />
          </div>
          <div style={{ marginBottom: '32px' }}>
            <DictableField
              label="Enfermedad Actual"
              value={enfermedadActual}
              onChange={setEnfermedadActual}
              placeholder="Desarrollo cronológico del cuadro clínico actual, síntomas, evolución y tratamientos previos..."
              rows={4}
            />
          </div>

          <h3 style={stepHeader}>Antecedentes Gineco-Obstétricos</h3>
          <div className="hce-grid-5" style={{ marginBottom: '24px' }}>
             {[ { l: 'Menarquia', v: menarquia, s: setMenarquia }, { l: 'Gestas', v: gesta, s: setGesta }, { l: 'Partos', v: para, s: setPara }, { l: 'Abortos', v: abortos, s: setAbortos }, { l: 'Cesáreas', v: cesareas, s: setCesareas } ].map((f) => (
                <div key={f.l}>
                  <label style={lbl}>{f.l}</label>
                  <input type="number" value={f.v} onChange={e => f.s(e.target.value === '' ? '' : Number(e.target.value))} style={inp} />
                </div>
             ))}
          </div>

          <div className="hce-grid-3" style={{ gap: '16px', marginBottom: '24px' }}>
             <div>
                <label style={lbl}>Menopausia</label>
                <div style={{ display: 'flex', gap: '8px' }}>
                  <button onClick={() => setMenopausia(true)} style={{...toggleBtn, ...(menopausia === true ? toggleActivo : {})}}>Sí</button>
                  <button onClick={() => setMenopausia(false)} style={{...toggleBtn, ...(menopausia === false ? toggleActivo : {})}}>No</button>
                </div>
                {menopausia && <input type="number" placeholder="Edad" value={edadMenopausia} onChange={e => setEdadMenopausia(e.target.value === '' ? '' : Number(e.target.value))} style={{...inp, marginTop: '8px'}} />}
             </div>
             <div>
                <label style={lbl}>Lactancia</label>
                <div style={{ display: 'flex', gap: '8px' }}>
                  <button onClick={() => setLactancia(true)} style={{...toggleBtn, ...(lactancia === true ? toggleActivo : {})}}>Sí</button>
                  <button onClick={() => setLactancia(false)} style={{...toggleBtn, ...(lactancia === false ? toggleActivo : {})}}>No</button>
                </div>
                {lactancia && <input type="number" placeholder="Meses" value={mesesLactancia} onChange={e => setMesesLactancia(e.target.value === '' ? '' : Number(e.target.value))} style={{...inp, marginTop: '8px'}} />}
             </div>
             <div>
                <label style={lbl}>Anticonceptivos</label>
                <div style={{ display: 'flex', gap: '8px' }}>
                  <button onClick={() => setAnticonceptivos(true)} style={{...toggleBtn, ...(anticonceptivos === true ? toggleActivo : {})}}>Sí</button>
                  <button onClick={() => setAnticonceptivos(false)} style={{...toggleBtn, ...(anticonceptivos === false ? toggleActivo : {})}}>No</button>
                </div>
                {anticonceptivos && <input type="text" placeholder="Tipo" value={tipoAnticonceptivo} onChange={e => setTipoAnticonceptivo(e.target.value)} style={{...inp, marginTop: '8px'}} />}
             </div>
          </div>
          <div style={{ display: `grid`, gridTemplateColumns: `repeat(2, 1fr)`, gap: `16px` }}>
             <div>
               <label style={lbl}>Terapia Hormonal Sustitutiva</label>
               <div style={{ display: `flex`, gap: `8px` }}>
                  <button onClick={() => setTerapiaHormonal(true)} style={{...toggleBtn, ...(terapiaHormonal === true ? toggleActivo : {})}}>Sí</button>
                  <button onClick={() => setTerapiaHormonal(false)} style={{...toggleBtn, ...(terapiaHormonal === false ? toggleActivo : {})}}>No</button>
                </div>
             </div>
             <div />
           </div>

           <h3 style={{ ...stepHeader, marginTop: `32px` }}>Antecedentes Familiares Oncológicos</h3>
           <div style={{ display: `flex`, flexDirection: `column`, gap: `16px` }}>
             <div style={{ padding: `20px`, borderRadius: `16px`, background: `var(--bg-elevated)`, border: `1px solid var(--border-color)` }}>
               <label style={lbl}>Cáncer de mama en familiares directos (1.º y 2.º grado)</label>
               <div style={{ display: `flex`, gap: `8px`, marginBottom: `12px` }}>
                 <button onClick={() => setCancerMamaFamiliar(cancerMamaFamiliar === true ? null : true)} style={{...toggleBtn, ...(cancerMamaFamiliar === true ? toggleActivo : {})}}>Sí</button>
                 <button onClick={() => setCancerMamaFamiliar(cancerMamaFamiliar === false ? null : false)} style={{...toggleBtn, ...(cancerMamaFamiliar === false ? toggleActivo : {})}}>No</button>
               </div>
               {cancerMamaFamiliar === true && (
                 <div style={{ marginTop: '12px' }}>
                   <DictableField
                     label="Parentesco y edad al diagnóstico"
                     value={parentescoEdadCancerMama}
                     onChange={setParentescoEdadCancerMama}
                     placeholder="Ej: Madre — 45 años, Hermana — 52 años..."
                     rows={3}
                   />
                 </div>
               )}
             </div>
             <div style={{ padding: `20px`, borderRadius: `16px`, background: `var(--bg-elevated)`, border: `1px solid var(--border-color)` }}>
               <label style={lbl}>Cáncer de ovario, páncreas o próstata en la familia</label>
               <div style={{ display: `flex`, gap: `8px` }}>
                 <button onClick={() => setCancerOvarioPancreasProstataFamiliar(cancerOvarioPancreasProstataFamiliar === true ? null : true)} style={{...toggleBtn, ...(cancerOvarioPancreasProstataFamiliar === true ? toggleActivo : {})}}>Sí</button>
                 <button onClick={() => setCancerOvarioPancreasProstataFamiliar(cancerOvarioPancreasProstataFamiliar === false ? null : false)} style={{...toggleBtn, ...(cancerOvarioPancreasProstataFamiliar === false ? toggleActivo : {})}}>No</button>
               </div>
             </div>
           </div>
        </div>

        {/* STEP 2: Examen Físico */}
        <div style={{ display: activeStep === 2 ? 'block' : 'none', animation: 'fadeIn 0.3s ease-out' }}>
          <h3 style={stepHeader}>Mastograma (Hallazgos Clínicos)</h3>
          <p style={{ color: 'var(--text-secondary)', marginBottom: '24px' }}>Haga clic en los cuadrantes para registrar nódulos, asimetrías o hallazgos.</p>
          <div style={{ background: 'var(--bg-elevated)', padding: '24px', borderRadius: '16px', border: '1px solid var(--border-color)' }}>
            <Mastograma mamaDerecha={mamaDer} mamaIzquierda={mamaIzq} onChange={(lat, data) => lat === 'der' ? setMamaDer(data) : setMamaIzq(data)} />
          </div>

          <h3 style={{ ...stepHeader, marginTop: '36px' }}>Estudios Complementarios y Exámenes Especiales</h3>
          <p style={{ color: 'var(--text-secondary)', marginBottom: '20px' }}>
            Hallazgos observados en los estudios de imagen / revisión directa de estudios.
          </p>
          <div className="hce-grid-2" style={{ gap: '20px' }}>
            <div>
              <DictableField
                label="Eco mamario"
                value={ecoMamario}
                onChange={setEcoMamario}
                placeholder="Hallazgos en ecografía mamaria bilateral (nódulos, quistes, vascularización Doppler, etc.)..."
                rows={4}
              />
            </div>
            <div>
              <DictableField
                label="Mamografía"
                value={mamografia}
                onChange={setMamografia}
                placeholder="Hallazgos en mamografía (densidad del parénquima, microcalcificaciones, asimetrías, distorsión)..."
                rows={4}
              />
            </div>
          </div>
        </div>

        {/* STEP 3: Estadificación & Plan */}
        <div style={{ display: activeStep === 3 ? 'block' : 'none', animation: 'fadeIn 0.3s ease-out' }}>
          <h3 style={stepHeader}>BI-RADS (ACR)</h3>
          <div className="hce-grid-2" style={{ gap: '24px', marginBottom: '16px' }}>
            {[ { l: 'Mama Derecha', v: biradsDer, s: setBiradsDer }, { l: 'Mama Izquierda', v: biradsIzq, s: setBiradsIzq } ].map((m) => (
              <div key={m.l}>
                <label style={lbl}>{m.l}</label>
                <div className="hce-wizard-steps">
                  {BIRADS_OPCIONES.map(opt => (
                    <button key={opt.value} onClick={() => m.s(m.v === opt.value ? '' : opt.value)}
                      style={{ padding: '12px', borderRadius: '12px', border: m.v === opt.value ? `2px solid ${opt.color}` : '1px solid var(--border-color)', background: m.v === opt.value ? `${opt.color}10` : 'var(--bg-elevated)', textAlign: 'left', cursor: 'pointer', transition: 'all 0.2s' }}>
                      <span style={{ fontWeight: 800, color: m.v === opt.value ? opt.color : 'var(--text-primary)' }}>{opt.label}</span> <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>{opt.desc}</span>
                    </button>
                  ))}
                </div>
              </div>
            ))}
          </div>
          {conductaBirads && <div style={{ marginBottom: '24px', padding: '16px', borderRadius: '12px', background: requiereConfirmacion ? 'var(--danger-light)' : 'var(--primary-light)', color: requiereConfirmacion ? 'var(--danger)' : 'var(--primary)', fontWeight: 700, textAlign: 'center' }}>{conductaBirads}</div>}
          {(biradsDer || biradsIzq) && (
             <div style={{ marginBottom: '20px' }}>
               <DictableField
                 label="Justificación"
                 required={requiereConfirmacion}
                 value={justificacionBirads}
                 onChange={setJustificacionBirads}
                 placeholder="Indique la justificación clínica de la categoría BI-RADS asignada..."
                 rows={3}
               />
             </div>
          )}
          <div style={{ marginBottom: '32px' }}>
            <DictableField
              label="Nota adicional"
              value={notaAdicionalBirads}
              onChange={setNotaAdicionalBirads}
              placeholder="Notas adicionales sobre la evaluación BI-RADS, correlación imagenológica o indicaciones..."
              rows={3}
            />
          </div>

          <h3 style={stepHeader}>TNM Clínico</h3>
          <div className="hce-grid-3" style={{ gap: '16px', marginBottom: '16px' }}>
             <select value={tnmT} onChange={e => setTnmT(e.target.value)} style={sel}><option value="">Tumor (T)</option>{TNM_T.map(o => <option key={o.value} value={o.value}>{o.value}</option>)}</select>
             <select value={tnmN} onChange={e => setTnmN(e.target.value)} style={sel}><option value="">Ganglios (N)</option>{TNM_N.map(o => <option key={o.value} value={o.value}>{o.value}</option>)}</select>
             <select value={tnmM} onChange={e => setTnmM(e.target.value)} style={sel}><option value="">Metástasis (M)</option>{TNM_M.map(o => <option key={o.value} value={o.value}>{o.value}</option>)}</select>
          </div>
          {estadioClinico && <div style={{ padding: '16px', borderRadius: '12px', background: 'var(--accent-light)', color: 'var(--accent)', fontWeight: 800, textAlign: 'center', marginBottom: '32px' }}>🎯 {estadioClinico}</div>}

          <h3 style={stepHeader}>Inmunohistoquímica (IHQ)</h3>
          <div className="hce-grid-2" style={{ gap: '20px', marginBottom: '16px' }}>
            <div>
              <label style={lbl}>Receptor de Estrógeno (RE)</label>
              <div style={{ display: 'flex', gap: '8px', marginBottom: '8px' }}>
                {['Positivo', 'Negativo'].map(v => (
                  <button key={v} onClick={() => setReResultado(v === reResultado ? '' : v)} style={{...toggleBtn, ...(reResultado === v ? toggleActivo : {})}}>{v}</button>
                ))}
              </div>
              {reResultado === 'Positivo' && <input type="number" placeholder="%" value={rePorcentaje} onChange={e => setRePorcentaje(e.target.value === '' ? '' : Number(e.target.value))} style={{...inp, width: '120px'}} />}
            </div>
            <div>
              <label style={lbl}>Receptor de Progesterona (RP)</label>
              <div style={{ display: 'flex', gap: '8px', marginBottom: '8px' }}>
                {['Positivo', 'Negativo'].map(v => (
                  <button key={v} onClick={() => setRpResultado(v === rpResultado ? '' : v)} style={{...toggleBtn, ...(rpResultado === v ? toggleActivo : {})}}>{v}</button>
                ))}
              </div>
              {rpResultado === 'Positivo' && <input type="number" placeholder="%" value={rpPorcentaje} onChange={e => setRpPorcentaje(e.target.value === '' ? '' : Number(e.target.value))} style={{...inp, width: '120px'}} />}
            </div>
            <div>
              <label style={lbl}>HER2/neu</label>
              <div style={{ display: 'flex', gap: '8px', marginBottom: '8px' }}>
                {['0', '1+', '2+', '3+'].map(v => (
                  <button key={v} onClick={() => setHer2(v === her2 ? '' : v)} style={{...toggleBtn, ...(her2 === v ? toggleActivo : {})}}>{v}</button>
                ))}
              </div>
              {her2 === '2+' && (
                <select value={her2Fish} onChange={e => setHer2Fish(e.target.value)} style={sel}>
                  <option value="">FISH Pendiente</option>
                  <option value="Amplificado">Amplificado</option>
                  <option value="No amplificado">No amplificado</option>
                </select>
              )}
            </div>
            <div>
              <label style={lbl}>Ki-67 (%)</label>
              <input type="number" value={ki67} onChange={e => setKi67(e.target.value === '' ? '' : Number(e.target.value))} style={{...inp, marginBottom: '12px', width: '120px'}} />
              <label style={lbl}>Grado Histológico</label>
              <div style={{ display: 'flex', gap: '8px' }}>
                {['GI', 'GII', 'GIII'].map(v => (
                  <button key={v} onClick={() => setGradoHistologico(v === gradoHistologico ? '' : v)} style={{...toggleBtn, ...(gradoHistologico === v ? toggleActivo : {})}}>{v}</button>
                ))}
              </div>
            </div>
          </div>
          {subtipo !== 'Pendiente' && <div style={{ padding: '16px', borderRadius: '12px', background: 'var(--primary-light)', color: 'var(--primary)', fontWeight: 800, textAlign: 'center', marginBottom: '32px' }}>🧬 Subtipo: {subtipo}</div>}

          <div style={{ marginTop: '36px' }}>
            <DictableField
              label="Plan de Manejo"
              value={planManejo}
              onChange={setPlanManejo}
              placeholder="Tratamiento, indicaciones farmacológicas, procedimientos, referencias..."
              rows={5}
            />
          </div>
          
          <div style={{ marginTop: '24px', width: '200px' }}>
            <label style={lbl}>Próxima cita en (días)</label>
            <input type="number" value={proximaCita} onChange={e => setProximaCita(e.target.value === '' ? '' : Number(e.target.value))} style={inp} />
          </div>
        </div>

        {/* ── Acciones de Navegación del Wizard ── */}
        <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '48px', paddingTop: '24px', borderTop: '1px solid var(--border-color)' }}>
          <Button variant="secondary" onClick={() => setActiveStep(s => Math.max(1, s - 1))} disabled={activeStep === 1}>
            ← Anterior
          </Button>
          
          {activeStep < totalSteps ? (
            <Button onClick={nextStep}>
              Siguiente <ChevronRight size={18} style={{ marginLeft: '4px' }} />
            </Button>
          ) : (
            <Button onClick={handleGuardar} loading={guardando} disabled={guardando} style={{ background: 'var(--primary)', color: 'white', fontWeight: 700, padding: '12px 32px', fontSize: '1.1rem' }}>
              {esModoEdicion ? 'Guardar Cambios de la Consulta' : 'Finalizar y Guardar Consulta'}
            </Button>
          )}
        </div>

      </div>
    </div>
  );
};

// ─── Estilos ──────────────────────────────────────────────────────────────
const lbl: React.CSSProperties = { display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px', textTransform: 'uppercase', letterSpacing: '0.05em' };
const stepHeader: React.CSSProperties = { fontSize: '1.4rem', fontWeight: 800, marginBottom: '24px', color: 'var(--text-primary)', borderBottom: '2px solid var(--bg-elevated)', paddingBottom: '12px' };
const sel: React.CSSProperties = { width: '100%', padding: '12px 16px', borderRadius: '12px', border: '1px solid var(--border-color)', background: 'var(--bg-elevated)', color: 'var(--text-primary)', fontSize: '0.95rem' };
const inp: React.CSSProperties = { width: '100%', padding: '12px 16px', borderRadius: '12px', border: '1px solid var(--border-color)', background: 'var(--bg-elevated)', color: 'var(--text-primary)', fontSize: '0.95rem' };
const toggleBtn: React.CSSProperties = { padding: '8px 20px', borderRadius: '10px', border: '1px solid var(--border-color)', background: 'var(--surface)', color: 'var(--text-secondary)', cursor: 'pointer', fontWeight: 600, transition: 'all 0.2s' };
const toggleActivo: React.CSSProperties = { background: 'var(--primary)', borderColor: 'var(--primary)', color: 'white' };
