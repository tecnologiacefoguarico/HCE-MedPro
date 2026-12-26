import React, { useState, useMemo } from 'react';
import { useParams, useNavigate, useSearchParams } from 'react-router-dom';
import { Button } from '../components/ui';
import { DictableField } from '../components/voice';
import { PelvisDiagrama, type HallazgoPelvico } from '../components/clinical/PelvisDiagrama';
import { Mastograma } from '../components/clinical/Mastograma';
import type { MamaData } from '../types';
import { crearConsultaGinecologia } from '../services/api';
import { useAuthStore } from '../stores/authStore';
import { CheckCircle, AlertTriangle, Check } from 'lucide-react';

const ORADS_OPCIONES = [
  { value: '1', label: 'O-RADS 1', desc: 'Riesgo <1% — Benigno definitivo', color: '#22c55e' },
  { value: '2', label: 'O-RADS 2', desc: 'Riesgo <5% — Probablemente benigno', color: '#3b82f6' },
  { value: '3', label: 'O-RADS 3', desc: 'Riesgo 5-50% — Indeterminado', color: '#f59e0b' },
  { value: '4', label: 'O-RADS 4', desc: 'Riesgo 50-90% — Sospechoso', color: '#ef4444' },
  { value: '5', label: 'O-RADS 5', desc: 'Riesgo >90% — Altamente sospechoso', color: '#dc2626' },
];

const TIPOS_CONSULTA_GINECO = ['Primera Vez', 'Control', 'Urgencia', 'Seguimiento', 'Control Prenatal', 'Control Postparto', 'Citologia'];

const mamaVacia: MamaData = {
  cuadrantes: { CSE: null, CSI: null, CII: null, CIE: null, retroareolar: null },
  piel: 'Normal',
  pezon: 'Normal',
  simetria: 'Simetrica',
  observacion_adicional: '',
};

export const ConsultaGinecologiaPage: React.FC = () => {
  const { idPaciente } = useParams<{ idPaciente: string }>();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { usuario } = useAuthStore();

  // ── Wizard state ──────────────────────────────────────────────────────────
  const [activeStep, setActiveStep] = useState(1);

  // ── Step 1: Datos de consulta ──────────────────────────────────────────────
  const tipoInicial = searchParams.get('tipo') || 'Primera Vez';
  const [tipoConsulta, setTipoConsulta] = useState(tipoInicial);
  const [motivoConsulta, setMotivoConsulta] = useState('');
  const [fechaConsulta, setFechaConsulta] = useState(new Date().toISOString().slice(0, 16));
  const [enfermedadActual, setEnfermedadActual] = useState('');

  // Signos vitales
  const [paSistolica, setPaSistolica] = useState<number | ''>('');
  const [paDiastolica, setPaDiastolica] = useState<number | ''>('');
  const [frecuenciaCardiaca, setFrecuenciaCardiaca] = useState<number | ''>('');
  const [peso, setPeso] = useState<number | ''>('');
  const [talla, setTalla] = useState<number | ''>('');
  const [estadoGeneral, setEstadoGeneral] = useState('');

  // ── Step 2: Gineco-obstétricos ──────────────────────────────────────────────
  const [gesta, setGesta] = useState<number | ''>('');
  const [para, setPara] = useState<number | ''>('');
  const [abortos, setAbortos] = useState<number | ''>('');
  const [cesareas, setCesareas] = useState<number | ''>('');
  const [hijosVivos, setHijosVivos] = useState<number | ''>('');
  const [menarquia, setMenarquia] = useState<number | ''>('');
  const [ciclosMenstruales, setCiclosMenstruales] = useState('');
  const [fum, setFum] = useState('');
  const [metodoAnticonceptivo, setMetodoAnticonceptivo] = useState('');
  const [anticonceptivoDetalle, setAnticonceptivoDetalle] = useState('');
  const [vacunacionVph, setVacunacionVph] = useState<boolean | null>(null);
  const [dosisVph, setDosisVph] = useState<number | ''>('');
  const [citologiaFecha, setCitologiaFecha] = useState('');
  const [citologiaHallazgo, setCitologiaHallazgo] = useState('');

  // ── 1. ANTECEDENTES PERSONALES, QUIRÚRGICOS E INFORMÁTICA MÉDICA ──
  const [patologiasCronicas, setPatologiasCronicas] = useState('');
  const [alergiasNiega, setAlergiasNiega] = useState<boolean | null>(null);
  const [alergiasDetalle, setAlergiasDetalle] = useState('');
  const [quirurgicosPelvicosAbdominales, setQuirurgicosPelvicosAbdominales] = useState('');
  const [riesgoAdherencial, setRiesgoAdherencial] = useState<'Bajo' | 'Moderado' | 'Alto' | ''>('');
  const [preferenciaAbordaje, setPreferenciaAbordaje] = useState<
    'v-NOTES' | 'Laparoscopia' | 'Cirugía Robótica' | 'Minilaparotomía' | ''
  >('');
  const [procedimientosPrevios, setProcedimientosPrevios] = useState('');

  // ── Step 3: Examen & O-RADS ───────────────────────────────────────────────
  const [hallazgosPelvicos, setHallazgosPelvicos] = useState<HallazgoPelvico[]>([]);
  const [mamaDer, setMamaDer] = useState<MamaData>(mamaVacia);
  const [mamaIzq, setMamaIzq] = useState<MamaData>(mamaVacia);
  const [oradsScore, setOradsScore] = useState('');
  const [figoInvasion, setFigoInvasion] = useState('');
  const [figoEstromal, setFigoEstromal] = useState<boolean | null>(null);
  const [compatibleDicom, setCompatibleDicom] = useState<boolean | null>(null);

  // ── Step 4: Diagnóstico & Plan ────────────────────────────────────────────
  const [modalidadesEstudios, setModalidadesEstudios] = useState<string[]>([]);
  const [descripcionEstudios, setDescripcionEstudios] = useState('');
  const [fechaEstudios, setFechaEstudios] = useState('');
  const [planManejo, setPlanManejo] = useState('');
  const [diagnosticos, setDiagnosticos] = useState<{ codigo: string; descripcion: string }[]>([]);
  const [nuevoDxCodigo, setNuevoDxCodigo] = useState('');
  const [nuevoDxDesc, setNuevoDxDesc] = useState('');
  const [proximaCita, setProximaCita] = useState<number | ''>('');

  // ── UI state ──────────────────────────────────────────────────────────────
  const [guardando, setGuardando] = useState(false);
  const [exito, setExito] = useState(false);
  const [error, setError] = useState('');

  // ── Computed ──────────────────────────────────────────────────────────────
  const imc = useMemo(() => {
    if (peso !== '' && talla !== '' && talla > 0) {
      return (peso / ((talla / 100) ** 2)).toFixed(1);
    }
    return '';
  }, [peso, talla]);

  const conductaOrads = useMemo(() => {
    if (!oradsScore) return '';
    if (['4', '5'].includes(oradsScore)) return '🚨 Remisión a consejo genético — Evaluación oncológica urgente';
    if (oradsScore === '3') return '⚠️ Seguimiento imagenológico a corto plazo';
    return '✅ Observación / Control de rutina';
  }, [oradsScore]);

  const requiereConfirmacionOrads = ['4', '5'].includes(oradsScore);

  const toggleModalidad = (mod: string) => {
    setModalidadesEstudios(prev =>
      prev.includes(mod) ? prev.filter(m => m !== mod) : [...prev, mod]
    );
  };

  // ── Acciones ──────────────────────────────────────────────────────────────
  const agregarDiagnostico = () => {
    if (!nuevoDxCodigo.trim() || !nuevoDxDesc.trim()) return;
    setDiagnosticos(prev => [...prev, { codigo: nuevoDxCodigo.toUpperCase(), descripcion: nuevoDxDesc }]);
    setNuevoDxCodigo('');
    setNuevoDxDesc('');
  };

  const handleGuardar = async () => {
    setError('');
    if (!idPaciente) { setError('ID de paciente no encontrado'); return; }
    if (!motivoConsulta.trim() || motivoConsulta.length < 10) {
      setError('El motivo de consulta debe tener al menos 10 caracteres'); return;
    }

    setGuardando(true);
    try {
      const payload: Record<string, unknown> = {
        id_paciente: idPaciente,
        fecha_consulta: new Date(fechaConsulta).toISOString(),
        especialidad: 'Ginecología y Obstetricia',
        tipo_consulta: tipoConsulta,
        motivo_consulta: motivoConsulta,
        ...(enfermedadActual && { enfermedad_actual: enfermedadActual }),
        antecedentes_personales: {
          patologias_cronicas_relevantes: patologiasCronicas || null,
          alergias: {
            niega: alergiasNiega === true,
            tiene_alergias: alergiasNiega === false,
            detalle: alergiasNiega === false ? alergiasDetalle : (alergiasNiega === true ? 'Niega alergias medicamentosas y ambientales' : null),
          },
          quirurgicos_pelvicos_abdominales: quirurgicosPelvicosAbdominales || null,
          riesgo_adherencial_estimado: riesgoAdherencial || null,
          preferencia_abordaje_quirurgico: preferenciaAbordaje || null,
          procedimientos_previos: procedimientosPrevios || null,
          nota_interoperabilidad: 'Registro compatible con estándares HL7/FHIR para intercambio de datos clínicos.',
        },
        ...(preferenciaAbordaje && { preferencia_abordaje_quirurgico: preferenciaAbordaje }),
        hl7_fhir_compatible: true,
        ...(gesta !== '' && { gesta }),
        ...(para !== '' && { para }),
        ...(abortos !== '' && { abortos }),
        ...(cesareas !== '' && { cesareas }),
        ...(hijosVivos !== '' && { hijos_vivos: hijosVivos }),
        ...(menarquia !== '' && { menarquia }),
        ...(ciclosMenstruales && { ciclos_menstruales: ciclosMenstruales }),
        ...(fum && { fum: new Date(fum).toISOString().split('T')[0] }),
        ...(metodoAnticonceptivo && { metodo_anticonceptivo: metodoAnticonceptivo }),
        ...(anticonceptivoDetalle && { anticonceptivo_detalle: anticonceptivoDetalle }),
        ...(vacunacionVph !== null && { vacunacion_vph: vacunacionVph }),
        ...(dosisVph !== '' && { dosis_vph: dosisVph }),
        ...(citologiaFecha && { citologia_vph_fecha: new Date(citologiaFecha).toISOString().split('T')[0] }),
        ...(citologiaHallazgo && { citologia_vph_hallazgo: citologiaHallazgo }),
        ...(paSistolica !== '' && { pa_sistolica: paSistolica }),
        ...(paDiastolica !== '' && { pa_diastolica: paDiastolica }),
        ...(frecuenciaCardiaca !== '' && { frecuencia_cardiaca: frecuenciaCardiaca }),
        ...(peso !== '' && { peso_kg: peso }),
        ...(talla !== '' && { talla_cm: talla }),
        ...(estadoGeneral && { estado_general: estadoGeneral }),
        ...(oradsScore && { orads_mr_score: oradsScore }),
        ...(figoInvasion && { figo_invasion_miometrial: figoInvasion }),
        ...(figoEstromal !== null && { figo_invasion_estromal: figoEstromal }),
        ...(compatibleDicom !== null && { compatible_dicom: compatibleDicom }),
        ...(hallazgosPelvicos.length && { 
          examen_pelvico: { 
            hallazgos: hallazgosPelvicos,
            total_hallazgos: hallazgosPelvicos.length,
            fecha_examen: new Date().toISOString()
          },
          hallazgos_pelvicos: hallazgosPelvicos 
        }),
        examen_mamario: {
          mama_derecha: mamaDer,
          mama_izquierda: mamaIzq,
        },
        ...((modalidadesEstudios.length || descripcionEstudios) && {
          estudios_complementarios: {
            modalidades: modalidadesEstudios,
            descripcion_hallazgos: descripcionEstudios || null,
            fecha_estudios: fechaEstudios || null,
          }
        }),
        ...(planManejo && { plan_manejo: planManejo }),
        ...(diagnosticos.length && { diagnosticos: diagnosticos.map((d, i) => ({ ...d, principal: i === 0 })) }),
        ...(proximaCita !== '' && { proxima_cita_dias: proximaCita }),
      };

      await crearConsultaGinecologia(payload);
      setExito(true);
      setTimeout(() => navigate(`/pacientes/${idPaciente}`), 2000);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Error al guardar');
    } finally {
      setGuardando(false);
    }
  };

  // ── Success screen ────────────────────────────────────────────────────────
  if (exito) {
    return (
      <div style={{ maxWidth: 600, margin: '100px auto', textAlign: 'center', animation: 'fadeIn 0.5s ease-out' }}>
        <CheckCircle size={80} color="var(--success)" style={{ marginBottom: '24px', opacity: 0.9 }} />
        <h2 style={{ fontSize: '2rem', fontWeight: 800, marginBottom: '12px' }}>Consulta Guardada</h2>
        <p style={{ color: 'var(--text-secondary)', fontSize: '1.1rem' }}>Redirigiendo al expediente...</p>
      </div>
    );
  }

  const steps = [
    { id: 1, title: 'Motivo & Vitales', desc: 'Consulta, signos vitales y motivo' },
    { id: 2, title: 'Gineco-Obstétricos', desc: 'Menarquia, gestas, anticoncepción, VPH' },
    { id: 3, title: 'Examen & O-RADS', desc: 'Hallazgos pélvicos y clasificación' },
    { id: 4, title: 'Diagnóstico & Plan', desc: 'CIE-10, FIGO y plan de manejo' },
  ];

  return (
    <div className="hce-wizard-layout">

      {/* ── Sidebar Navigation (Zen Wizard) ── */}
      <div className="hce-wizard-sidebar">
        <div className="hce-wizard-sticky">
          <Button variant="ghost" onClick={() => navigate(-1)} style={{ marginBottom: '24px', paddingLeft: 0 }}>
            ← Volver al paciente
          </Button>
          <h2 style={{ fontSize: '1.4rem', fontWeight: 800, marginBottom: '24px' }}>Ginecología y Obstetricia</h2>

          <div className="hce-wizard-steps">
            {steps.map(step => (
              <button
                key={step.id}
                onClick={() => setActiveStep(step.id)}
                style={{
                  textAlign: 'left', padding: '16px', borderRadius: '16px',
                  background: activeStep === step.id ? 'var(--primary-light)' : 'transparent',
                  border: activeStep === step.id ? '1px solid var(--primary)' : '1px solid transparent',
                  cursor: 'pointer', transition: 'all 0.2s ease', display: 'flex', alignItems: 'center', gap: '12px'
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

        {/* ── STEP 1: Motivo & Vitales ── */}
        <div style={{ display: activeStep === 1 ? 'block' : 'none', animation: 'fadeIn 0.3s ease-out' }}>
          <h3 style={stepHeader}>Datos de la Consulta</h3>
          <div className="hce-grid-2" style={{ marginBottom: '16px' }}>
            <div>
              <label style={lbl}>Tipo de Consulta</label>
              <select value={tipoConsulta} onChange={e => setTipoConsulta(e.target.value)} style={sel}>
                {TIPOS_CONSULTA_GINECO.map(t => <option key={t} value={t}>{t}</option>)}
              </select>
            </div>
            <div>
              <label style={lbl}>Fecha de la Consulta</label>
              <input type="datetime-local" value={fechaConsulta} onChange={e => setFechaConsulta(e.target.value)} style={inp} />
            </div>
          </div>
          <div style={{ marginBottom: '16px' }}>
            <DictableField
              label="Motivo de Consulta"
              required
              value={motivoConsulta}
              onChange={setMotivoConsulta}
              placeholder="Describa el motivo principal (mínimo 10 caracteres)..."
              rows={3}
            />
          </div>
          <div style={{ marginBottom: '32px' }}>
            <DictableField
              label="Enfermedad Actual"
              value={enfermedadActual}
              onChange={setEnfermedadActual}
              placeholder="Descripción de la enfermedad actual, síntomas y evolución..."
              rows={3}
            />
          </div>

          <h3 style={stepHeader}>Signos Vitales y Antropometría</h3>
          <div className="hce-grid-4" style={{ marginBottom: '12px' }}>
            <div>
              <label style={lbl}>PA Sistólica</label>
              <input type="number" value={paSistolica} onChange={e => setPaSistolica(e.target.value === '' ? '' : Number(e.target.value))} min={60} max={250} style={inp} />
            </div>
            <div>
              <label style={lbl}>PA Diastólica</label>
              <input type="number" value={paDiastolica} onChange={e => setPaDiastolica(e.target.value === '' ? '' : Number(e.target.value))} min={30} max={150} style={inp} />
            </div>
            <div>
              <label style={lbl}>Frec. Cardíaca</label>
              <input type="number" value={frecuenciaCardiaca} onChange={e => setFrecuenciaCardiaca(e.target.value === '' ? '' : Number(e.target.value))} min={30} max={220} style={inp} />
            </div>
            <div>
              <label style={lbl}>Estado General</label>
              <input type="text" value={estadoGeneral} onChange={e => setEstadoGeneral(e.target.value)} placeholder="Bueno / Regular" style={inp} />
            </div>
          </div>
          <div className="hce-grid-3">
            <div>
              <label style={lbl}>Peso (kg)</label>
              <input type="number" value={peso} onChange={e => setPeso(e.target.value === '' ? '' : Number(e.target.value))} min={2} max={500} step={0.1} style={inp} />
            </div>
            <div>
              <label style={lbl}>Talla (cm)</label>
              <input type="number" value={talla} onChange={e => setTalla(e.target.value === '' ? '' : Number(e.target.value))} min={30} max={250} style={inp} />
            </div>
            <div>
              <label style={lbl}>IMC Calculado</label>
              <div style={{ padding: '10px 12px', borderRadius: 'var(--radius-md)', background: 'var(--bg-elevated)', border: '1px solid var(--border-color)', fontWeight: 700, fontSize: '1rem', color: imc ? 'var(--primary)' : 'var(--text-secondary)' }}>
                {imc ? `${imc} kg/m²` : '—'}
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px', marginTop: '32px', paddingTop: '24px', borderTop: '1px solid var(--border-color)' }}>
            <Button variant="ghost" onClick={() => navigate(-1)}>Cancelar</Button>
            <Button onClick={() => setActiveStep(2)}>Continuar →</Button>
          </div>
        </div>

        {/* ── STEP 2: Gineco-Obstétricos ── */}
        <div style={{ display: activeStep === 2 ? 'block' : 'none', animation: 'fadeIn 0.3s ease-out' }}>

          {/* 1. ANTECEDENTES PERSONALES, QUIRÚRGICOS E INFORMÁTICA MÉDICA */}
          <div style={{
            background: 'var(--bg-elevated)',
            border: '1px solid var(--border-color)',
            borderRadius: '16px',
            padding: '24px',
            marginBottom: '32px',
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px', borderBottom: '1px solid var(--border-color)', paddingBottom: '12px' }}>
              <div>
                <h3 style={{ ...stepHeader, margin: 0 }}>1. Antecedentes Personales, Quirúrgicos e Informática Médica</h3>
                <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', marginTop: '4px' }}>
                  Evaluación prequirúrgica ginecológica y estratificación de riesgo adherencial
                </p>
              </div>
              <div style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '6px',
                padding: '4px 10px',
                borderRadius: '999px',
                background: 'rgba(56, 189, 248, 0.12)',
                border: '1px solid rgba(56, 189, 248, 0.3)',
                color: 'var(--primary, #38bdf8)',
                fontSize: '0.75rem',
                fontWeight: 700,
              }}>
                <span style={{ width: '6px', height: '6px', borderRadius: '50%', background: 'var(--primary, #38bdf8)' }} />
                HL7 / FHIR R4
              </div>
            </div>

            {/* • Patologías Crónicas Relevantes */}
            <div style={{ marginBottom: '20px' }}>
              <DictableField
                label="• Patologías Crónicas Relevantes"
                value={patologiasCronicas}
                onChange={setPatologiasCronicas}
                placeholder="Hipertensión, diabetes, hipotiroidismo, coagulopatías, cardiopatías, nefropatías..."
                rows={2}
              />
            </div>

            {/* • Alergias (Fármacos / Látex / Otros) */}
            <div style={{ marginBottom: '20px' }}>
              <label style={lbl}>• Alergias (Fármacos / Látex / Otros)</label>
              <div style={{ display: 'flex', gap: '10px', alignItems: 'center', marginTop: '6px', marginBottom: '8px' }}>
                <button
                  type="button"
                  onClick={() => {
                    setAlergiasNiega(true);
                    setAlergiasDetalle('');
                  }}
                  style={{
                    ...toggleBtn,
                    ...(alergiasNiega === true ? { background: 'var(--success, #22c55e)', color: '#fff', borderColor: 'var(--success, #22c55e)', fontWeight: 700 } : {}),
                  }}
                >
                  [ Niega Alergias ]
                </button>
                <button
                  type="button"
                  onClick={() => setAlergiasNiega(false)}
                  style={{
                    ...toggleBtn,
                    ...(alergiasNiega === false ? { background: 'var(--danger, #ef4444)', color: '#fff', borderColor: 'var(--danger, #ef4444)', fontWeight: 700 } : {}),
                  }}
                >
                  [ Sí presenta Alergias ]
                </button>
              </div>

              {alergiasNiega === false && (
                <div style={{ marginTop: '8px' }}>
                  <DictableField
                    value={alergiasDetalle}
                    onChange={setAlergiasDetalle}
                    placeholder="Detalle los fármacos (ej: Penicilina, AINEs), Látex u otras sustancias y tipo de reacción..."
                    rows={2}
                    error={!alergiasDetalle.trim() ? 'Especifique los fármacos o agentes causantes de la alergia' : undefined}
                  />
                </div>
              )}
            </div>

            {/* • Antecedentes Quirúrgicos Pélvicos/Abdominales */}
            <div style={{ marginBottom: '20px' }}>
              <DictableField
                label="• Antecedentes Quirúrgicos Pélvicos/Abdominales"
                value={quirurgicosPelvicosAbdominales}
                onChange={setQuirurgicosPelvicosAbdominales}
                placeholder="Cesáreas previas, miomectomías, apendicectomía, laparotomías, cirugías anexiales, endometriosis quirúrgica previa..."
                rows={2}
              />
            </div>

            {/* • Riesgo adherencial estimado */}
            <div style={{ marginBottom: '24px' }}>
              <label style={lbl}>• Riesgo adherencial estimado</label>
              <div className="hce-grid-3" style={{ gap: '10px', marginTop: '6px' }}>
                {[
                  { valor: 'Bajo', desc: 'Sin cirugías previas o 1 laparoscópica no compleja', color: '#22c55e' },
                  { valor: 'Moderado', desc: '1-2 cesáreas o laparotomía previa no complicada', color: '#f59e0b' },
                  { valor: 'Alto', desc: '≥2 cesáreas, endometriosis severa, peritonitis previa', color: '#ef4444' },
                ].map((item) => {
                  const activo = riesgoAdherencial === item.valor;
                  return (
                    <button
                      key={item.valor}
                      type="button"
                      onClick={() => setRiesgoAdherencial(activo ? '' : (item.valor as any))}
                      style={{
                        padding: '12px 14px',
                        borderRadius: '12px',
                        border: activo ? `2px solid ${item.color}` : '1px solid var(--border-color)',
                        background: activo ? `${item.color}15` : 'var(--surface)',
                        textAlign: 'left',
                        cursor: 'pointer',
                        transition: 'all 0.2s ease',
                      }}
                    >
                      <div style={{ fontWeight: 800, color: activo ? item.color : 'var(--text-primary)', fontSize: '0.9rem' }}>
                        [ {item.valor} ]
                      </div>
                      <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '4px', lineHeight: 1.3 }}>
                        {item.desc}
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* • Preferencia de Abordaje Quirúrgico */}
            <div style={{ marginBottom: '20px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
                <label style={{ ...lbl, margin: 0 }}>• Preferencia de Abordaje Quirúrgico</label>
                <span style={{ fontSize: '0.75rem', color: 'var(--primary, #38bdf8)', fontWeight: 600 }}>
                  (Evidencia SEGO 2026)
                </span>
              </div>
              <div className="hce-grid-2" style={{ gap: '10px' }}>
                {[
                  { valor: 'v-NOTES', label: 'v-NOTES (Evidencia SEGO 2026)', desc: 'Cirugía endoscópica transluminal por orificios naturales' },
                  { valor: 'Laparoscopia', label: 'Laparoscopia', desc: 'Abordaje mínimamente invasivo multipuerto / monopuerto' },
                  { valor: 'Cirugía Robótica', label: 'Cirugía Robótica (Histerectomía)', desc: 'Plataforma robótica asistida para alta precisión' },
                  { valor: 'Minilaparotomía', label: 'Minilaparotomía', desc: 'Incisión reducida Suprapúbica' },
                ].map((opt) => {
                  const activo = preferenciaAbordaje === opt.valor;
                  return (
                    <button
                      key={opt.valor}
                      type="button"
                      onClick={() => setPreferenciaAbordaje(activo ? '' : (opt.valor as any))}
                      style={{
                        padding: '12px 16px',
                        borderRadius: '12px',
                        border: activo ? '2px solid var(--primary)' : '1px solid var(--border-color)',
                        background: activo ? 'rgba(56, 189, 248, 0.12)' : 'var(--surface)',
                        textAlign: 'left',
                        cursor: 'pointer',
                        transition: 'all 0.2s ease',
                      }}
                    >
                      <div style={{ fontWeight: 700, color: activo ? 'var(--primary)' : 'var(--text-primary)', fontSize: '0.88rem' }}>
                        {opt.label}
                      </div>
                      <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '2px' }}>
                        {opt.desc}
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* • Procedimientos Previos */}
            <div style={{ marginBottom: '20px' }}>
              <DictableField
                label="• Procedimientos Previos"
                value={procedimientosPrevios}
                onChange={setProcedimientosPrevios}
                placeholder="Histeroscopias, legrados biópsicos, conizaciones, cerclajes, polipectomías..."
                rows={2}
              />
            </div>

            {/* • Nota de Interoperabilidad HL7/FHIR */}
            <div style={{
              display: 'flex',
              alignItems: 'center',
              gap: '12px',
              padding: '12px 16px',
              borderRadius: '10px',
              background: 'rgba(56, 189, 248, 0.08)',
              border: '1px solid rgba(56, 189, 248, 0.25)',
              marginTop: '12px',
            }}>
              <Check size={18} color="var(--primary, #38bdf8)" />
              <div style={{ fontSize: '0.82rem', color: 'var(--text-primary)', lineHeight: 1.4 }}>
                <strong>Nota de Interoperabilidad:</strong> Registro compatible con estándares HL7/FHIR para intercambio de datos clínicos (recursos <code>AllergyIntolerance</code>, <code>Condition</code> y <code>Procedure</code>).
              </div>
            </div>
          </div>

          <h3 style={stepHeader}>Fórmula Obstétrica</h3>
          <div className="hce-grid-5" style={{ marginBottom: '24px' }}>
            {[
              { label: 'Gestas', val: gesta, set: setGesta },
              { label: 'Partos', val: para, set: setPara },
              { label: 'Abortos', val: abortos, set: setAbortos },
              { label: 'Cesáreas', val: cesareas, set: setCesareas },
              { label: 'Hijos Vivos', val: hijosVivos, set: setHijosVivos },
            ].map(({ label, val, set }) => (
              <div key={label}>
                <label style={lbl}>{label}</label>
                <input type="number" value={val} onChange={e => set(e.target.value === '' ? '' : Number(e.target.value))} min={0} max={25} style={inp} />
              </div>
            ))}
          </div>

          <h3 style={stepHeader}>Menstruación & Anticoncepción</h3>
          <div className="hce-grid-3" style={{ marginBottom: '16px' }}>
            <div>
              <label style={lbl}>Menarquía (años 8–20)</label>
              <input type="number" value={menarquia} onChange={e => setMenarquia(e.target.value === '' ? '' : Number(e.target.value))} min={8} max={20} style={inp} />
            </div>
            <div>
              <label style={lbl}>Ciclos Menstruales</label>
              <input type="text" value={ciclosMenstruales} onChange={e => setCiclosMenstruales(e.target.value)} placeholder="Ej: 28/5 regulares" style={inp} />
            </div>
            <div>
              <label style={lbl}>FUM</label>
              <input type="date" value={fum} onChange={e => setFum(e.target.value)} style={inp} />
            </div>
          </div>
          <div className="hce-grid-2" style={{ gap: '12px', marginBottom: '24px' }}>
            <div>
              <label style={lbl}>Método Anticonceptivo</label>
              <select value={metodoAnticonceptivo} onChange={e => setMetodoAnticonceptivo(e.target.value)} style={sel}>
                <option value="">Ninguno</option>
                <option value="Implante subdérmico">Implante subdérmico</option>
                <option value="DIU">DIU</option>
                <option value="Pastillas">Pastillas</option>
                <option value="Condón">Condón</option>
                <option value="Inyectable">Inyectable</option>
                <option value="Otro">Otro</option>
              </select>
              {metodoAnticonceptivo === 'Otro' && (
                <input type="text" value={anticonceptivoDetalle} onChange={e => setAnticonceptivoDetalle(e.target.value)}
                  placeholder="Especifique..." style={{ ...inp, marginTop: '8px' }} />
              )}
            </div>
            <div>
              <label style={lbl}>Vacunación VPH</label>
              <div style={{ display: 'flex', gap: '8px', marginBottom: '8px' }}>
                {[{ v: true, l: 'Sí' }, { v: false, l: 'No' }].map(({ v, l }) => (
                  <button key={l} onClick={() => setVacunacionVph(v)}
                    style={{ ...toggleBtn, ...(vacunacionVph === v ? toggleActivo : {}) }}>{l}</button>
                ))}
              </div>
              {vacunacionVph && (
                <input type="number" value={dosisVph} onChange={e => setDosisVph(e.target.value === '' ? '' : Number(e.target.value))}
                  placeholder="Dosis (0-3)" min={0} max={3} style={{ ...inp, width: '120px' }} />
              )}
            </div>
          </div>

          <h3 style={stepHeader}>Citología / HPV</h3>
          <div className="hce-grid-1-2">
            <div>
              <label style={lbl}>Fecha Citología</label>
              <input type="date" value={citologiaFecha} onChange={e => setCitologiaFecha(e.target.value)} style={inp} />
            </div>
            <div>
              <label style={lbl}>Hallazgo / Resultado HPV</label>
              <input type="text" value={citologiaHallazgo} onChange={e => setCitologiaHallazgo(e.target.value)}
                placeholder="Hallazgo citológico / resultado HPV" style={inp} />
            </div>
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px', marginTop: '32px', paddingTop: '24px', borderTop: '1px solid var(--border-color)' }}>
            <Button variant="ghost" onClick={() => setActiveStep(1)}>← Anterior</Button>
            <Button onClick={() => setActiveStep(3)}>Continuar →</Button>
          </div>
        </div>

        {/* ── STEP 3: Examen & O-RADS ── */}
        <div style={{ display: activeStep === 3 ? 'block' : 'none', animation: 'fadeIn 0.3s ease-out' }}>
          <h3 style={stepHeader}>Examen Pélvico Interactivo</h3>
          <p style={{ color: 'var(--text-secondary)', marginBottom: '16px', fontSize: '0.9rem' }}>
            Seleccione zona en el diagrama para registrar hallazgos pélvicos.
          </p>
          <div style={{ background: 'var(--bg-elevated)', padding: '24px', borderRadius: '16px', border: '1px solid var(--border-color)', marginBottom: '32px' }}>
            <PelvisDiagrama hallazgos={hallazgosPelvicos} onChange={setHallazgosPelvicos} />
          </div>

          <h3 style={stepHeader}>Mastograma Interactivo (Hallazgos Clínicos)</h3>
          <p style={{ color: 'var(--text-secondary)', marginBottom: '16px', fontSize: '0.9rem' }}>
            Haga clic en los cuadrantes para registrar nódulos, asimetrías o hallazgos. Observación adicional por cada mama.
          </p>
          <div style={{ background: 'var(--bg-elevated)', padding: '24px', borderRadius: '16px', border: '1px solid var(--border-color)', marginBottom: '32px' }}>
            <Mastograma
              mamaDerecha={mamaDer}
              mamaIzquierda={mamaIzq}
              onChange={(lat, data) => lat === 'der' ? setMamaDer(data) : setMamaIzq(data)}
            />
          </div>

          <h3 style={stepHeader}>Clasificación O-RADS (Ovario)</h3>
          <div className="hce-grid-2" style={{ gap: '24px', marginBottom: '32px' }}>
            <div>
              <label style={lbl}>O-RADS MR Score</label>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                {ORADS_OPCIONES.map(opt => (
                  <button key={opt.value} onClick={() => setOradsScore(oradsScore === opt.value ? '' : opt.value)}
                    style={{
                      padding: '10px 14px', borderRadius: 'var(--radius-md)',
                      border: oradsScore === opt.value ? `2px solid ${opt.color}` : '1px solid var(--border-color)',
                      background: oradsScore === opt.value ? `${opt.color}18` : 'var(--surface)',
                      textAlign: 'left', cursor: 'pointer', transition: 'var(--transition)',
                    }}
                  >
                    <span style={{ fontWeight: 700, color: oradsScore === opt.value ? opt.color : 'var(--text-primary)', fontSize: '0.85rem' }}>{opt.label}</span>
                    <span style={{ color: 'var(--text-secondary)', fontSize: '0.78rem', marginLeft: '8px' }}>{opt.desc}</span>
                  </button>
                ))}
              </div>
              {conductaOrads && (
                <div style={{ marginTop: '12px', padding: '10px', borderRadius: 'var(--radius-md)', background: requiereConfirmacionOrads ? 'var(--danger-light)' : 'var(--primary-light)', border: `1px solid ${requiereConfirmacionOrads ? 'var(--danger)' : 'var(--primary)'}`, fontWeight: 600, fontSize: '0.85rem' }}>
                  {conductaOrads}
                </div>
              )}
            </div>
            <div>
              <div style={{ marginBottom: '16px' }}>
                <label style={lbl}>Invasión Miometrial (FIGO)</label>
                <div style={{ display: 'flex', gap: '8px' }}>
                  {[{ v: '<50', l: '<50% (IA)' }, { v: '>50', l: '>50% (IB)' }].map(({ v, l }) => (
                    <button key={v} onClick={() => setFigoInvasion(figoInvasion === v ? '' : v)}
                      style={{ ...toggleBtn, ...(figoInvasion === v ? toggleActivo : {}) }}>{l}</button>
                  ))}
                </div>
              </div>
              <div style={{ marginBottom: '16px' }}>
                <label style={lbl}>Invasión Estromal Cervical</label>
                <div style={{ display: 'flex', gap: '8px' }}>
                  {[{ v: true, l: 'Sí (Estadio II)' }, { v: false, l: 'No' }].map(({ v, l }) => (
                    <button key={l} onClick={() => setFigoEstromal(figoEstromal === v ? null : v)}
                      style={{ ...toggleBtn, ...(figoEstromal === v ? toggleActivo : {}) }}>{l}</button>
                  ))}
                </div>
              </div>
              <div>
                <label style={lbl}>¿Estudio DICOM compatible?</label>
                <div style={{ display: 'flex', gap: '8px' }}>
                  {[{ v: true, l: 'Sí' }, { v: false, l: 'No' }].map(({ v, l }) => (
                    <button key={l} onClick={() => setCompatibleDicom(compatibleDicom === v ? null : v)}
                      style={{ ...toggleBtn, ...(compatibleDicom === v ? toggleActivo : {}) }}>{l}</button>
                  ))}
                </div>
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px', marginTop: '32px', paddingTop: '24px', borderTop: '1px solid var(--border-color)' }}>
            <Button variant="ghost" onClick={() => setActiveStep(2)}>← Anterior</Button>
            <Button onClick={() => setActiveStep(4)}>Continuar →</Button>
          </div>
        </div>

        {/* ── STEP 4: Diagnóstico & Plan ── */}
        <div style={{ display: activeStep === 4 ? 'block' : 'none', animation: 'fadeIn 0.3s ease-out' }}>

          <h3 style={stepHeader}>Estudios Complementarios y Exámenes Especiales</h3>
          <p style={{ color: 'var(--text-secondary)', marginBottom: '16px', fontSize: '0.9rem' }}>
            Hallazgos observados en los estudios de imagen / revisión directa de estudios.
          </p>
          <div style={{ background: 'var(--bg-elevated)', padding: '24px', borderRadius: '16px', border: '1px solid var(--border-color)', marginBottom: '32px' }}>
            <label style={lbl}>Modalidades de Estudio</label>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginBottom: '20px' }}>
              {['Ecografía', 'Ecografía Doppler', 'Resonancia magnética', 'Tomografía computarizada', 'Mamografía', 'Histerosalpingografía (HSG)'].map(mod => (
                <button key={mod} onClick={() => toggleModalidad(mod)}
                  style={{
                    padding: '8px 14px', borderRadius: 'var(--radius-md)', cursor: 'pointer',
                    fontWeight: 600, fontSize: '0.82rem', transition: 'var(--transition)',
                    border: modalidadesEstudios.includes(mod) ? '2px solid var(--primary)' : '1px solid var(--border-color)',
                    background: modalidadesEstudios.includes(mod) ? 'var(--primary-light)' : 'var(--surface)',
                    color: modalidadesEstudios.includes(mod) ? 'var(--primary)' : 'var(--text-secondary)',
                  }}>
                  {modalidadesEstudios.includes(mod) && <Check size={14} style={{ marginRight: '4px', verticalAlign: 'middle' }} />}
                  {mod}
                </button>
              ))}
            </div>
            <div style={{ marginBottom: '16px' }}>
              <DictableField
                label="Descripción de los hallazgos"
                value={descripcionEstudios}
                onChange={setDescripcionEstudios}
                placeholder="Describa los hallazgos observados en los estudios de imagen y/o revisión directa..."
                rows={4}
              />
            </div>
            <div>
              <label style={lbl}>Fecha de Estudios</label>
              <input type="date" value={fechaEstudios} onChange={e => setFechaEstudios(e.target.value)} style={{ ...inp, width: '200px' }} />
            </div>
          </div>

          <h3 style={stepHeader}>Diagnósticos CIE-10</h3>
          <div className="hce-dx-row" style={{ display: 'flex', gap: '8px', marginBottom: '12px' }}>
            <input type="text" value={nuevoDxCodigo} onChange={e => setNuevoDxCodigo(e.target.value)}
              placeholder="Ej: N97.0" style={{ ...inp, width: '120px' }}
              onKeyDown={e => e.key === 'Enter' && agregarDiagnostico()} />
            <input type="text" value={nuevoDxDesc} onChange={e => setNuevoDxDesc(e.target.value)}
              placeholder="Descripción del diagnóstico" style={{ ...inp, flex: 1 }}
              onKeyDown={e => e.key === 'Enter' && agregarDiagnostico()} />
            <Button onClick={agregarDiagnostico} size="sm">Agregar</Button>
          </div>
          {diagnosticos.map((d, i) => (
            <div key={i} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '8px 12px', borderRadius: 'var(--radius-md)', background: i === 0 ? 'var(--primary-light)' : 'var(--bg-elevated)', border: `1px solid ${i === 0 ? 'var(--primary)' : 'var(--border-color)'}`, marginBottom: '6px' }}>
              <span>
                <strong style={{ color: 'var(--primary)' }}>{d.codigo}</strong>{' '}
                <span style={{ fontSize: '0.85rem' }}>{d.descripcion}</span>
                {i === 0 && <span style={{ marginLeft: '8px', fontSize: '0.75rem', color: 'var(--primary)', fontWeight: 600 }}>(Principal)</span>}
              </span>
              <button onClick={() => setDiagnosticos(prev => prev.filter((_, idx) => idx !== i))}
                style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'var(--danger)', fontWeight: 700 }}>✕</button>
            </div>
          ))}
          {diagnosticos.length === 0 && <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>Sin diagnósticos agregados</p>}

          <h3 style={{ ...stepHeader, marginTop: '32px' }}>Plan de Manejo y Próxima Cita</h3>
          <div style={{ marginBottom: '16px' }}>
            <DictableField
              label="Plan terapéutico y de seguimiento"
              value={planManejo}
              onChange={setPlanManejo}
              placeholder="Indicaciones, estudios, interconsultas..."
              rows={4}
            />
          </div>
          <div>
            <label style={lbl}>Próxima cita (días)</label>
            <input type="number" value={proximaCita} onChange={e => setProximaCita(e.target.value === '' ? '' : Number(e.target.value))}
              placeholder="Ej: 30" min={1} max={730} style={{ ...inp, width: '160px' }} />
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px', marginTop: '32px', paddingTop: '24px', borderTop: '1px solid var(--border-color)' }}>
            <Button variant="ghost" onClick={() => setActiveStep(3)}>← Anterior</Button>
            <Button onClick={handleGuardar} loading={guardando} disabled={guardando}>
              💾 Guardar Consulta
            </Button>
          </div>
        </div>

      </div>
    </div>
  );
};

// ─── Estilos ──────────────────────────────────────────────────────────────────
const stepHeader: React.CSSProperties = {
  fontSize: '1.25rem', fontWeight: 800, color: 'var(--text-primary)',
  marginBottom: '20px', paddingBottom: '12px', borderBottom: '1px solid var(--border-color)',
};

const lbl: React.CSSProperties = {
  display: 'block', fontSize: '0.78rem', fontWeight: 600,
  color: 'var(--text-secondary)', marginBottom: '6px',
  textTransform: 'uppercase', letterSpacing: '0.04em',
};

const sel: React.CSSProperties = {
  width: '100%', padding: '10px 12px', borderRadius: 'var(--radius-md)',
  border: '1px solid var(--border-color)', background: 'var(--bg-elevated)',
  color: 'var(--text-primary)', fontSize: '0.88rem',
};

const inp: React.CSSProperties = {
  padding: '10px 12px', borderRadius: 'var(--radius-md)',
  border: '1px solid var(--border-color)', background: 'var(--bg-elevated)',
  color: 'var(--text-primary)', fontSize: '0.88rem', width: '100%',
};

const toggleBtn: React.CSSProperties = {
  padding: '7px 16px', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)',
  background: 'var(--surface)', color: 'var(--text-secondary)', cursor: 'pointer',
  fontWeight: 600, fontSize: '0.85rem', transition: 'var(--transition)',
};

const toggleActivo: React.CSSProperties = {
  background: 'var(--primary)', borderColor: 'var(--primary)', color: 'white',
};
