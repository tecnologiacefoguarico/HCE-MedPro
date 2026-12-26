// frontend/src/pages/ConsultaCirugiaPage.tsx
// Formulario clínico COMPLETO de Cirugía General
// Conectado a /api/v1/consultas/cirugia

import React, { useState, useMemo } from 'react';
import { useParams, useNavigate, useSearchParams } from 'react-router-dom';
import { Button } from '../components/ui';
import { DictableField } from '../components/voice';
import { crearConsultaCirugia } from '../services/api';
import { useAuthStore } from '../stores/authStore';
import { CheckCircle, AlertTriangle, Check } from 'lucide-react';

// ─── Constantes clínicas ──────────────────────────────────────────────────────

const ASA_OPTIONS = [
  { value: 'ASA I',   label: 'ASA I',   desc: 'Paciente sano sin enfermedad sistémica', riesgo: 'bajo' },
  { value: 'ASA II',  label: 'ASA II',  desc: 'Enfermedad sistémica leve, sin limitación funcional', riesgo: 'bajo' },
  { value: 'ASA III', label: 'ASA III', desc: 'Enfermedad sistémica grave, con limitación funcional', riesgo: 'moderado' },
  { value: 'ASA IV',  label: 'ASA IV',  desc: 'Enfermedad sistémica que amenaza la vida', riesgo: 'alto' },
  { value: 'ASA V',   label: 'ASA V',   desc: 'Moribundo, no sobrevivirá sin cirugía', riesgo: 'muy-alto' },
  { value: 'ASA VI',  label: 'ASA VI',  desc: 'Muerte cerebral, donante de órganos', riesgo: 'n/a' },
];

const CUADRANTES_ABDOMEN = [
  'Fosa ilíaca derecha',
  'Fosa ilíaca izquierda',
  'Hipocondrio derecho',
  'Hipocondrio izquierdo',
  'Epigastrio',
  'Mesogastrio / Umbilical',
  'Hipogastrio',
  'Flanco derecho',
  'Flanco izquierdo',
];

const SIGNOS_ABDOMEN = [
  { id: 'murphy',    nombre: 'Murphy',    desc: 'Colecistitis aguda' },
  { id: 'mcburney',  nombre: 'McBurney',  desc: 'Apendicitis aguda' },
  { id: 'blumberg',  nombre: 'Blumberg',  desc: 'Peritonismo / irritación peritoneal' },
  { id: 'rovsing',   nombre: 'Rovsing',   desc: 'Apendicitis (dolor contralateral)' },
  { id: 'psoas',     nombre: 'Psoas',     desc: 'Apendicitis retrocecal' },
  { id: 'obturador', nombre: 'Obturador', desc: 'Apendicitis pélvica' },
  { id: 'giordano',  nombre: 'Giordano',  desc: 'Pielonefritis / cólico renal' },
];



// ─── Componente principal ─────────────────────────────────────────────────────
export const ConsultaCirugiaPage: React.FC = () => {
  const { idPaciente } = useParams<{ idPaciente: string }>();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { usuario } = useAuthStore();

  const [activeStep, setActiveStep] = useState(1);

  // 1. Datos de la consulta
  const tipoInicial = searchParams.get('tipo') || 'Primera Vez';
  const [tipoConsulta, setTipoConsulta] = useState(tipoInicial);
  const [motivoConsulta, setMotivoConsulta] = useState('');
  const [enfermedadActual, setEnfermedadActual] = useState('');
  const [fechaConsulta, setFechaConsulta] = useState(new Date().toISOString().slice(0, 16));

  // 2. Antecedentes del paciente
  // 2.1 Patológicos
  const [hta, setHta] = useState(false);
  const [dm, setDm] = useState(false);
  const [cardiopatias, setCardiopatias] = useState(false);
  const [asmaEpoc, setAsmaEpoc] = useState(false);
  const [enfermedadRenal, setEnfermedadRenal] = useState(false);
  const [enfermedadesOtras, setEnfermedadesOtras] = useState('');
  const [cirugiasPrevias, setCirugiasPrevias] = useState('');
  const [alergiasMedicamentosas, setAlergiasMedicamentosas] = useState('');
  const [alergiasOtras, setAlergiasOtras] = useState('');
  const [transfusionalesRealizadas, setTransfusionalesRealizadas] = useState<boolean | null>(null);
  const [transfusionalesReacciones, setTransfusionalesReacciones] = useState('');
  const [medicacionActual, setMedicacionActual] = useState('');

  // 2.2 No Patológicos y Hábitos
  const [tabacoConsume, setTabacoConsume] = useState<boolean | null>(null);
  const [tabacoFrecuencia, setTabacoFrecuencia] = useState('');
  const [alcoholConsume, setAlcoholConsume] = useState<boolean | null>(null);
  const [alcoholFrecuencia, setAlcoholFrecuencia] = useState('');
  const [drogasConsume, setDrogasConsume] = useState<boolean | null>(null);
  const [drogasEspecificar, setDrogasEspecificar] = useState('');

  // 2.3 Familiares
  const [antFamCardiovasculares, setAntFamCardiovasculares] = useState('');
  const [antFamDiabetes, setAntFamDiabetes] = useState('');
  const [antFamOncologicos, setAntFamOncologicos] = useState('');
  const [antFamOtros, setAntFamOtros] = useState('');

  // Signos vitales
  const [presionArterial, setPresionArterial] = useState('');
  const [fc, setFc] = useState<number | ''>('');
  const [fr, setFr] = useState<number | ''>('');
  const [temperatura, setTemperatura] = useState<number | ''>('');
  const [satO2, setSatO2] = useState<number | ''>('');
  const [peso, setPeso] = useState<number | ''>('');
  const [talla, setTalla] = useState<number | ''>('');

  // IMC calculado
  const imc = useMemo(() => {
    if (typeof peso === 'number' && typeof talla === 'number' && talla > 0) {
      return (peso / Math.pow(talla / 100, 2)).toFixed(1);
    }
    return null;
  }, [peso, talla]);

  // ASA
  const [asa, setAsa] = useState('');
  const [justificacionAsa, setJustificacionAsa] = useState('');

  // Examen abdominal
  const [inspeccion, setInspeccion] = useState('');
  const [rha, setRha] = useState('');
  const [palpSuperficial, setPalpSuperficial] = useState('');
  const [palpProfunda, setPalpProfunda] = useState('');
  const [cuadrantesDolorosos, setCuadrantesDolorosos] = useState<string[]>([]);
  const [signosPositivos, setSignosPositivos] = useState<string[]>([]);
  const [hepatomegalia, setHepatomegalia] = useState(false);
  const [esplenomegalia, setEsplenomegalia] = useState(false);
  const [ascitis, setAscitis] = useState(false);

  const toggleSigno = (id: string) =>
    setSignosPositivos(prev => prev.includes(id) ? prev.filter(x => x !== id) : [...prev, id]);
  const toggleCuadrante = (c: string) =>
    setCuadrantesDolorosos(prev => prev.includes(c) ? prev.filter(x => x !== c) : [...prev, c]);

  // 4. Estudios complementarios y exámenes especiales
  const [estudiosImagenologia, setEstudiosImagenologia] = useState('');
  const [hallazgosImagenDirecta, setHallazgosImagenDirecta] = useState('');
  const [pruebasExamenesEspeciales, setPruebasExamenesEspeciales] = useState('');

  // Procedimiento quirúrgico
  const [procedimientoPlaneado, setProcedimientoPlaneado] = useState('');
  const [tecnicaAnestesia, setTecnicaAnestesia] = useState('');
  const [tiempoQuirurgico, setTiempoQuirurgico] = useState<number | ''>('');
  const [consentimiento, setConsentimiento] = useState(false);

  // Diagnósticos CIE-10
  const [diagnosticos, setDiagnosticos] = useState<{ codigo: string; descripcion: string }[]>([]);
  const [nuevoDxCodigo, setNuevoDxCodigo] = useState('');
  const [nuevoDxDesc, setNuevoDxDesc] = useState('');

  // Plan
  const [planManejo, setPlanManejo] = useState('');
  const [proximaCita, setProximaCita] = useState<number | ''>('');

  // 5. Información adicional
  const [informacionAdicional, setInformacionAdicional] = useState('');

  const [guardando, setGuardando] = useState(false);
  const [exito, setExito] = useState(false);
  const [error, setError] = useState('');

  const asaSeleccionada = ASA_OPTIONS.find(x => x.value === asa);
  const asaAltoRiesgo = asaSeleccionada?.riesgo === 'alto' || asaSeleccionada?.riesgo === 'muy-alto';

  // ── Agregar diagnóstico ──────────────────────────────────────────────────
  const agregarDiagnostico = () => {
    if (!nuevoDxCodigo.trim() || !nuevoDxDesc.trim()) return;
    setDiagnosticos(prev => [...prev, { codigo: nuevoDxCodigo.toUpperCase(), descripcion: nuevoDxDesc }]);
    setNuevoDxCodigo('');
    setNuevoDxDesc('');
  };

  // ── Guardar → backend ────────────────────────────────────────────────────
  const handleGuardar = async () => {
    setError('');
    if (!idPaciente) { setError('ID de paciente no encontrado'); return; }
    if (!motivoConsulta.trim() || motivoConsulta.length < 10) {
      setError('El motivo de consulta debe tener al menos 10 caracteres'); return;
    }
    if (!consentimiento) {
      setError('El consentimiento informado es obligatorio para cualquier procedimiento quirúrgico'); return;
    }
    if (asaAltoRiesgo && !justificacionAsa.trim()) {
      setError('ASA de alto riesgo (IV-V) requiere justificación documentada'); return;
    }

    setGuardando(true);
    try {
      const antecedentesPayload = {
        patologicos: {
          enfermedades: {
            hta,
            dm,
            cardiopatias,
            asma_epoc: asmaEpoc,
            enfermedad_renal: enfermedadRenal,
            otras: enfermedadesOtras,
          },
          cirugias_previas: cirugiasPrevias,
          alergias: {
            medicamentosas: alergiasMedicamentosas,
            otras: alergiasOtras,
          },
          transfusionales: {
            realizadas: transfusionalesRealizadas,
            reacciones: transfusionalesReacciones,
          },
          medicacion_actual: medicacionActual,
        },
        no_patologicos: {
          tabaco: {
            consume: tabacoConsume,
            frecuencia_anos: tabacoFrecuencia,
          },
          alcohol: {
            consume: alcoholConsume,
            frecuencia: alcoholFrecuencia,
          },
          drogas: {
            consume: drogasConsume,
            especificar: drogasEspecificar,
          },
        },
        familiares: {
          cardiovasculares_hta: antFamCardiovasculares,
          diabetes_endocrinopatias: antFamDiabetes,
          oncologicos: antFamOncologicos,
          otros: antFamOtros,
        },
      };

      const estudiosComplementariosPayload = (estudiosImagenologia || hallazgosImagenDirecta || pruebasExamenesEspeciales)
        ? {
          estudios_imagenologia: estudiosImagenologia,
          hallazgos_imagen_directa: hallazgosImagenDirecta,
          pruebas_examenes_especiales: pruebasExamenesEspeciales,
        }
        : undefined;

      const examenAbdominal = (inspeccion || rha || palpSuperficial || palpProfunda || cuadrantesDolorosos.length || signosPositivos.length)
        ? {
          inspeccion: inspeccion || 'Sin alteraciones',
          ruidos_hidroaereos: rha || 'Normales',
          palpacion_superficial: palpSuperficial || 'Sin alteraciones',
          palpacion_profunda: palpProfunda || 'Sin alteraciones',
          dolor_localizado: cuadrantesDolorosos.length > 0,
          cuadrantes_dolorosos: cuadrantesDolorosos,
          signos_peritoneales: Object.fromEntries(
            SIGNOS_ABDOMEN.map(s => [s.id, signosPositivos.includes(s.id)])
          ),
          megalias: { hepatomegalia, esplenomegalia },
          ascitis,
        }
        : undefined;

      const payload: Record<string, unknown> = {
        id_paciente: idPaciente,
        fecha_consulta: new Date(fechaConsulta).toISOString(),
        especialidad: 'Cirugía General',
        tipo_consulta: tipoConsulta,
        motivo_consulta: motivoConsulta,
        ...(enfermedadActual && { enfermedad_actual: enfermedadActual }),
        antecedentes: antecedentesPayload,
        // Signos vitales
        ...(presionArterial && { presion_arterial: presionArterial }),
        ...(fc !== '' && { frecuencia_cardiaca: fc }),
        ...(fr !== '' && { frecuencia_respiratoria: fr }),
        ...(temperatura !== '' && { temperatura }),
        ...(satO2 !== '' && { saturacion_o2: satO2 }),
        ...(peso !== '' && { peso_kg: peso }),
        ...(talla !== '' && { talla_cm: talla }),
        // ASA
        ...(asa && { asa }),
        ...(justificacionAsa && { justificacion_asa: justificacionAsa }),
        // Examen abdominal
        ...(examenAbdominal && { examen_abdominal: examenAbdominal }),
        // Estudios complementarios
        ...(estudiosComplementariosPayload && { estudios_complementarios: estudiosComplementariosPayload }),
        // Procedimiento
        ...(procedimientoPlaneado && { procedimiento_planeado: procedimientoPlaneado }),
        consentimiento_firmado: consentimiento,
        ...(tecnicaAnestesia && { tecnica_anestesia: tecnicaAnestesia }),
        ...(tiempoQuirurgico !== '' && { tiempo_quirurgico_min: tiempoQuirurgico }),
        // Plan y diagnósticos
        ...(diagnosticos.length && { diagnosticos: diagnosticos.map((d, i) => ({ ...d, principal: i === 0 })) }),
        ...(planManejo && { plan_manejo: planManejo }),
        ...(proximaCita !== '' && { proxima_cita_dias: proximaCita }),
        ...(informacionAdicional && { informacion_adicional: informacionAdicional }),
      };

      await crearConsultaCirugia(payload);
      setExito(true);
      setTimeout(() => navigate(`/pacientes/${idPaciente}`), 2000);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Error al guardar la consulta');
    } finally {
      setGuardando(false);
    }
  };

  // ─── Render ───────────────────────────────────────────────────────────────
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
    { id: 1, title: 'Motivo & Antecedentes', desc: 'Datos de consulta y antecedentes del paciente' },
    { id: 2, title: 'Examen Físico & ASA', desc: 'Signos vitales, ASA y examen abdominal' },
    { id: 3, title: 'Evaluación Quirúrgica', desc: 'Estudios e intervenciones planeadas' },
    { id: 4, title: 'Diagnóstico & Plan', desc: 'CIE-10, notas y plan de manejo' },
  ];

  return (
    <div className="hce-wizard-layout">
      
      {/* ── Sidebar Navigation (Zen Wizard) ── */}
      <div className="hce-wizard-sidebar">
        <div className="hce-wizard-sticky">
          <Button variant="ghost" onClick={() => navigate(-1)} style={{ marginBottom: '24px', paddingLeft: 0 }}>
            ← Volver al paciente
          </Button>
          <h2 style={{ fontSize: '1.4rem', fontWeight: 800, marginBottom: '24px' }}>Cirugía General</h2>
          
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

        {/* STEP 1: Motivo & Antecedentes */}
        <div style={{ display: activeStep === 1 ? 'block' : 'none', animation: 'fadeIn 0.3s ease-out' }}>
          <h3 style={stepHeader}>1. Datos de la Consulta</h3>
          <div style={{ marginBottom: '32px' }}>
            <div className="hce-grid-2">
                      <div>
                        <label style={lbl}>Tipo de Consulta</label>
                        <select value={tipoConsulta} onChange={e => setTipoConsulta(e.target.value)} style={sel}>
                          {['Primera Vez', 'Control', 'Urgencia', 'Seguimiento', 'Preoperatorio', 'Postoperatorio'].map(t => (
                            <option key={t} value={t}>{t}</option>
                          ))}
                        </select>
                      </div>
                      <div>
                        <label style={lbl}>Fecha de la Consulta</label>
                        <input type="datetime-local" value={fechaConsulta} onChange={e => setFechaConsulta(e.target.value)} style={inp} />
                      </div>
                    </div>
                    <div style={{ marginTop: '16px' }}>
                      <DictableField
                        label="Motivo de Consulta"
                        required
                        value={motivoConsulta}
                        onChange={setMotivoConsulta}
                        placeholder="Describa el motivo principal de la consulta quirúrgica..."
                        rows={3}
                      />
                    </div>
                    <div style={{ marginTop: '20px' }}>
                      <DictableField
                        label="Enfermedad Actual"
                        value={enfermedadActual}
                        onChange={setEnfermedadActual}
                        placeholder="Describa el curso cronológico y detalle de la enfermedad actual..."
                        rows={4}
                      />
                    </div>
          </div>
          <h3 style={stepHeader}>2. Antecedentes del Paciente</h3>
          <div style={{ marginBottom: '32px' }}>
            {/* 2.1 Personales Patológicos */}
                    <div style={{ marginBottom: '20px', padding: '16px', background: 'var(--bg-elevated)', borderRadius: 'var(--radius-md)' }}>
                      <h4 style={subhead}>2.1. Antecedentes Personales Patológicos</h4>
                      
                      <div style={{ marginBottom: '14px' }}>
                        <label style={lbl}>Enfermedades Médicas/Sistémicas</label>
                        <div className="hce-grid-3" style={{ gap: '10px', marginTop: '6px' }}>
                          {[
                            { label: 'Hipertensión Arterial (HTA)', state: hta, set: setHta },
                            { label: 'Diabetes Mellitus (DM)', state: dm, set: setDm },
                            { label: 'Cardiopatías', state: cardiopatias, set: setCardiopatias },
                            { label: 'Asma / EPOC', state: asmaEpoc, set: setAsmaEpoc },
                            { label: 'Enfermedad Renal', state: enfermedadRenal, set: setEnfermedadRenal },
                          ].map(({ label, state, set }) => (
                            <label key={label} style={checkLabelStyle(state)}>
                              <input type="checkbox" checked={state} onChange={e => set(e.target.checked)} style={{ width: '16px', height: '16px' }} />
                              <span style={{ fontSize: '0.85rem' }}>{label}</span>
                            </label>
                          ))}
                        </div>
                        <div style={{ marginTop: '8px' }}>
                          <label style={{ ...lbl, fontSize: '0.73rem' }}>Otras enfermedades médicas</label>
                          <input
                            type="text"
                            value={enfermedadesOtras}
                            onChange={e => setEnfermedadesOtras(e.target.value)}
                            placeholder="Especificar otras patologías médicas..."
                            style={inp}
                          />
                        </div>
                      </div>
            
                      <div style={{ marginBottom: '14px' }}>
                        <label style={lbl}>Cirugías Previas (Antecedentes Quirúrgicos)</label>
                        <span style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>
                          *(Detallar tipo de intervención, fecha aproximada, lugar y complicaciones si existieron)*
                        </span>
                        <DictableField
                          value={cirugiasPrevias}
                          onChange={setCirugiasPrevias}
                          placeholder="Ej: Apendicectomía (2015, Hosp. Central, sin complicaciones)..."
                          rows={2}
                        />
                      </div>
            
                      <div className="hce-grid-2" style={{ marginBottom: '14px', gap: '12px' }}>
                        <div>
                          <label style={lbl}>Alergias Medicamentosas</label>
                          <input
                            type="text"
                            value={alergiasMedicamentosas}
                            onChange={e => setAlergiasMedicamentosas(e.target.value)}
                            placeholder="Ej: Penicilina, AINEs, Dipirona..."
                            style={inp}
                          />
                        </div>
                        <div>
                          <label style={lbl}>Alergias Alimentos / Alérgenos / Látex / Yodo</label>
                          <input
                            type="text"
                            value={alergiasOtras}
                            onChange={e => setAlergiasOtras(e.target.value)}
                            placeholder="Ej: Mariscos, Látex, Contraste yodado..."
                            style={inp}
                          />
                        </div>
                      </div>
            
                      <div style={{ marginBottom: '14px' }}>
                        <label style={lbl}>Transfusionales</label>
                        <div style={{ display: 'flex', gap: '16px', alignItems: 'center', marginBottom: '8px' }}>
                          <span style={{ fontSize: '0.85rem', fontWeight: 600 }}>¿Transfusiones previas?</span>
                          <button
                            type="button"
                            onClick={() => setTransfusionalesRealizadas(true)}
                            style={btnRadioStyle(transfusionalesRealizadas === true)}
                          >
                            Sí
                          </button>
                          <button
                            type="button"
                            onClick={() => setTransfusionalesRealizadas(false)}
                            style={btnRadioStyle(transfusionalesRealizadas === false)}
                          >
                            No
                          </button>
                        </div>
                        {transfusionalesRealizadas === true && (
                          <div>
                            <label style={{ ...lbl, fontSize: '0.73rem' }}>Reacciones adversas</label>
                            <input
                              type="text"
                              value={transfusionalesReacciones}
                              onChange={e => setTransfusionalesReacciones(e.target.value)}
                              placeholder="Detallar si hubo fiebre, urticaria o hemólisis..."
                              style={inp}
                            />
                          </div>
                        )}
                      </div>
            
                      <div>
                        <DictableField
                          label="Tratamiento Médico Habitual / Medicación Actual"
                          value={medicacionActual}
                          onChange={setMedicacionActual}
                          placeholder="Describa fármacos, dosis, posología y anticoagulantes/antiagregantes..."
                          rows={2}
                        />
                      </div>
                    </div>
            
                    {/* 2.2 Personales No Patológicos y Hábitos */}
                    <div style={{ marginBottom: '20px', padding: '16px', background: 'var(--bg-elevated)', borderRadius: 'var(--radius-md)' }}>
                      <h4 style={subhead}>2.2. Antecedentes Personales No Patológicos y Hábitos Psicobiológicos</h4>
                      
                      {/* Tabaco */}
                      <div className="hce-grid-habit" style={{ marginBottom: '12px' }}>
                        <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
                          <span style={{ fontSize: '0.85rem', fontWeight: 600 }}>Tabaco / Cigarrillo:</span>
                          <button type="button" onClick={() => setTabacoConsume(true)} style={btnRadioStyle(tabacoConsume === true)}>Sí</button>
                          <button type="button" onClick={() => setTabacoConsume(false)} style={btnRadioStyle(tabacoConsume === false)}>No</button>
                        </div>
                        {tabacoConsume === true && (
                          <input
                            type="text"
                            value={tabacoFrecuencia}
                            onChange={e => setTabacoFrecuencia(e.target.value)}
                            placeholder="Frecuencia / Cigarrillos por día / Años de consumo..."
                            style={inp}
                          />
                        )}
                      </div>
            
                      {/* Alcohol */}
                      <div className="hce-grid-habit" style={{ marginBottom: '12px' }}>
                        <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
                          <span style={{ fontSize: '0.85rem', fontWeight: 600 }}>Alcohol:</span>
                          <button type="button" onClick={() => setAlcoholConsume(true)} style={btnRadioStyle(alcoholConsume === true)}>Sí</button>
                          <button type="button" onClick={() => setAlcoholConsume(false)} style={btnRadioStyle(alcoholConsume === false)}>No</button>
                        </div>
                        {alcoholConsume === true && (
                          <input
                            type="text"
                            value={alcoholFrecuencia}
                            onChange={e => setAlcoholFrecuencia(e.target.value)}
                            placeholder="Frecuencia (Ocasional / Semanal / Diario / Tipo)..."
                            style={inp}
                          />
                        )}
                      </div>
            
                      {/* Drogas */}
                      <div className="hce-grid-habit">
                        <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
                          <span style={{ fontSize: '0.85rem', fontWeight: 600 }}>Drogas / Sustancias:</span>
                          <button type="button" onClick={() => setDrogasConsume(true)} style={btnRadioStyle(drogasConsume === true)}>Sí</button>
                          <button type="button" onClick={() => setDrogasConsume(false)} style={btnRadioStyle(drogasConsume === false)}>No</button>
                        </div>
                        {drogasConsume === true && (
                          <input
                            type="text"
                            value={drogasEspecificar}
                            onChange={e => setDrogasEspecificar(e.target.value)}
                            placeholder="Especificar sustancia y frecuencia de consumo..."
                            style={inp}
                          />
                        )}
                      </div>
                    </div>
            
                    {/* 2.3 Antecedentes Familiares */}
                    <div style={{ padding: '16px', background: 'var(--bg-elevated)', borderRadius: 'var(--radius-md)' }}>
                      <h4 style={subhead}>2.3. Antecedentes Familiares (Padres, Hermanos, Hijos)</h4>
                      <div className="hce-grid-2" style={{ gap: '12px' }}>
                        <div>
                          <label style={lbl}>Cardiovasculares / HTA</label>
                          <input
                            type="text"
                            value={antFamCardiovasculares}
                            onChange={e => setAntFamCardiovasculares(e.target.value)}
                            placeholder="Padre HTA, Madre IAM..."
                            style={inp}
                          />
                        </div>
                        <div>
                          <label style={lbl}>Diabetes / Endocrinopatías</label>
                          <input
                            type="text"
                            value={antFamDiabetes}
                            onChange={e => setAntFamDiabetes(e.target.value)}
                            placeholder="Madre DM2..."
                            style={inp}
                          />
                        </div>
                        <div>
                          <label style={lbl}>Oncológicos (Cáncer/Neoplasias)</label>
                          <input
                            type="text"
                            value={antFamOncologicos}
                            onChange={e => setAntFamOncologicos(e.target.value)}
                            placeholder="Tío materno Ca Colon..."
                            style={inp}
                          />
                        </div>
                        <div>
                          <label style={lbl}>Otros (Congénitos, Quirúrgicos, etc.)</label>
                          <input
                            type="text"
                            value={antFamOtros}
                            onChange={e => setAntFamOtros(e.target.value)}
                            placeholder="Enfermedades renales, hemofilia..."
                            style={inp}
                          />
                        </div>
                      </div>
                    </div>
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px', marginTop: '32px', paddingTop: '24px', borderTop: '1px solid var(--border-color)' }}>
            <Button variant="ghost" onClick={() => navigate(-1)}>Cancelar</Button>
            {activeStep < 4 ? (
              <Button onClick={() => setActiveStep(s => s + 1)}>Continuar →</Button>
            ) : (
              <Button onClick={handleGuardar} loading={guardando} disabled={guardando || !consentimiento}>💾 Guardar Consulta</Button>
            )}
          </div>
        </div>

        {/* STEP 2: Examen Físico & ASA */}
        <div style={{ display: activeStep === 2 ? 'block' : 'none', animation: 'fadeIn 0.3s ease-out' }}>
          <h3 style={stepHeader}>Signos Vitales y Antropometría</h3>
          <div style={{ marginBottom: '32px' }}>
            <div className="hce-grid-4">
                      <div>
                        <label style={lbl}>PA (mmHg)</label>
                        <input
                          type="text"
                          value={presionArterial}
                          onChange={e => setPresionArterial(e.target.value)}
                          placeholder="120/80"
                          style={inp}
                        />
                      </div>
                      <div>
                        <label style={lbl}>FC (lpm)</label>
                        <input type="number" value={fc} onChange={e => setFc(e.target.value === '' ? '' : Number(e.target.value))} min={30} max={250} placeholder="72" style={inp} />
                      </div>
                      <div>
                        <label style={lbl}>FR (rpm)</label>
                        <input type="number" value={fr} onChange={e => setFr(e.target.value === '' ? '' : Number(e.target.value))} min={8} max={50} placeholder="16" style={inp} />
                      </div>
                      <div>
                        <label style={lbl}>Temp. (°C)</label>
                        <input type="number" value={temperatura} onChange={e => setTemperatura(e.target.value === '' ? '' : Number(e.target.value))} min={34} max={42} step={0.1} placeholder="36.6" style={inp} />
                      </div>
                      <div>
                        <label style={lbl}>SatO₂ (%)</label>
                        <input type="number" value={satO2} onChange={e => setSatO2(e.target.value === '' ? '' : Number(e.target.value))} min={50} max={100} step={0.1} placeholder="98" style={inp} />
                      </div>
                      <div>
                        <label style={lbl}>Peso (kg)</label>
                        <input type="number" value={peso} onChange={e => setPeso(e.target.value === '' ? '' : Number(e.target.value))} min={2} max={500} step={0.1} placeholder="70" style={inp} />
                      </div>
                      <div>
                        <label style={lbl}>Talla (cm)</label>
                        <input type="number" value={talla} onChange={e => setTalla(e.target.value === '' ? '' : Number(e.target.value))} min={30} max={250} step={0.1} placeholder="165" style={inp} />
                      </div>
                      <div>
                        <label style={lbl}>IMC (calculado)</label>
                        <div style={{ ...inp, background: 'var(--bg-elevated)', color: 'var(--text-secondary)', fontWeight: 700 }}>
                          {imc ? `${imc} kg/m²` : '—'}
                        </div>
                      </div>
                    </div>
          </div>
          <h3 style={stepHeader}>Escala ASA — Riesgo Anestésico</h3>
          <div style={{ marginBottom: '32px' }}>
            <div className="hce-grid-2" style={{ gap: '10px' }}>
                      {ASA_OPTIONS.map(opt => {
                        const activo = asa === opt.value;
                        const color = opt.riesgo === 'alto' ? '#ef4444' : opt.riesgo === 'muy-alto' ? '#b91c1c' :
                          opt.riesgo === 'moderado' ? '#f59e0b' : opt.riesgo === 'n/a' ? '#6b7280' : '#22c55e';
                        return (
                          <button
                            key={opt.value}
                            type="button"
                            onClick={() => { setAsa(opt.value); setJustificacionAsa(''); }}
                            style={{
                              padding: '12px 14px',
                              borderRadius: 'var(--radius-md)',
                              border: activo ? `2px solid ${color}` : '1px solid var(--border-color)',
                              background: activo ? `${color}18` : 'var(--surface)',
                              textAlign: 'left',
                              cursor: 'pointer',
                              transition: 'var(--transition)',
                            }}
                          >
                            <div style={{ fontWeight: 800, color: activo ? color : 'var(--text-primary)', fontSize: '1rem' }}>{opt.label}</div>
                            <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginTop: '3px' }}>{opt.desc}</div>
                          </button>
                        );
                      })}
                    </div>
                    {asa && (
                      <div style={{ marginTop: '14px' }}>
                        <DictableField
                          label={`Justificación ASA${asaAltoRiesgo ? ' * (obligatoria para ASA IV-V)' : ''}`}
                          required={asaAltoRiesgo}
                          value={justificacionAsa}
                          onChange={setJustificacionAsa}
                          placeholder="Describa las comorbilidades y limitaciones funcionales que fundamentan la clasificación..."
                          rows={3}
                        />
                      </div>
                    )}
                    {asaAltoRiesgo && (
                      <div style={{
                        marginTop: '12px', padding: '12px', borderRadius: 'var(--radius-md)',
                        background: 'var(--danger-light)', border: '1px solid var(--danger)', color: 'var(--danger)', fontWeight: 600,
                      }}>
                        ⚠️ {asa} — Requiere evaluación anestesiológica preoperatoria documentada
                      </div>
                    )}
          </div>
          <h3 style={stepHeader}>Examen Físico Abdominal</h3>
          <div style={{ marginBottom: '32px' }}>
            <div className="hce-grid-2" style={{ gap: '12px', marginBottom: '16px' }}>
                      <div>
                        <label style={lbl}>Inspección</label>
                        <textarea
                          value={inspeccion}
                          onChange={e => setInspeccion(e.target.value)}
                          placeholder="Describe la inspección abdominal..."
                          rows={2}
                          style={{ ...inp, resize: 'vertical' }}
                        />
                      </div>
                      <div>
                        <label style={lbl}>Ruidos hidroaéreos</label>
                        <select value={rha} onChange={e => setRha(e.target.value)} style={sel}>
                          <option value="">Seleccionar</option>
                          {['Normales', 'Aumentados', 'Disminuidos', 'Ausentes'].map(v => (
                            <option key={v} value={v}>{v}</option>
                          ))}
                        </select>
                      </div>
                      <div>
                        <label style={lbl}>Palpación superficial</label>
                        <textarea
                          value={palpSuperficial}
                          onChange={e => setPalpSuperficial(e.target.value)}
                          placeholder="Hallazgos en palpación superficial..."
                          rows={2}
                          style={{ ...inp, resize: 'vertical' }}
                        />
                      </div>
                      <div>
                        <label style={lbl}>Palpación profunda</label>
                        <textarea
                          value={palpProfunda}
                          onChange={e => setPalpProfunda(e.target.value)}
                          placeholder="Hallazgos en palpación profunda..."
                          rows={2}
                          style={{ ...inp, resize: 'vertical' }}
                        />
                      </div>
                    </div>
            
                    <label style={lbl}>Cuadrantes con dolor</label>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginBottom: '16px' }}>
                      {CUADRANTES_ABDOMEN.map(c => (
                        <button
                          key={c}
                          type="button"
                          onClick={() => toggleCuadrante(c)}
                          style={{
                            padding: '6px 12px',
                            borderRadius: '20px',
                            border: cuadrantesDolorosos.includes(c) ? '2px solid var(--danger)' : '1px solid var(--border-color)',
                            background: cuadrantesDolorosos.includes(c) ? 'var(--danger-light)' : 'var(--surface)',
                            color: cuadrantesDolorosos.includes(c) ? 'var(--danger)' : 'var(--text-secondary)',
                            cursor: 'pointer',
                            fontSize: '0.8rem',
                            fontWeight: cuadrantesDolorosos.includes(c) ? 700 : 400,
                            transition: 'var(--transition)',
                          }}
                        >{c}</button>
                      ))}
                    </div>
            
                    <label style={lbl}>Signos clínicos positivos</label>
                    <div className="hce-grid-3" style={{ gap: '8px', marginBottom: '16px' }}>
                      {SIGNOS_ABDOMEN.map(s => (
                        <button
                          key={s.id}
                          type="button"
                          onClick={() => toggleSigno(s.id)}
                          style={{
                            padding: '10px', borderRadius: 'var(--radius-md)', textAlign: 'left', cursor: 'pointer',
                            border: signosPositivos.includes(s.id) ? '2px solid var(--danger)' : '1px solid var(--border-color)',
                            background: signosPositivos.includes(s.id) ? 'var(--danger-light)' : 'var(--surface)',
                            transition: 'var(--transition)',
                          }}
                        >
                          <div style={{ fontWeight: 700, color: signosPositivos.includes(s.id) ? 'var(--danger)' : 'var(--text-primary)', fontSize: '0.85rem' }}>
                            {signosPositivos.includes(s.id) ? '✓ ' : ''}{s.nombre}
                          </div>
                          <div style={{ fontSize: '0.72rem', color: 'var(--text-secondary)', marginTop: '2px' }}>{s.desc}</div>
                        </button>
                      ))}
                    </div>
            
                    <div style={{ display: 'flex', gap: '20px' }}>
                      {[
                        { label: 'Hepatomegalia', val: hepatomegalia, set: setHepatomegalia },
                        { label: 'Esplenomegalia', val: esplenomegalia, set: setEsplenomegalia },
                        { label: 'Ascitis', val: ascitis, set: setAscitis },
                      ].map(({ label, val, set }) => (
                        <label key={label} style={{ display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer' }}>
                          <input type="checkbox" checked={val} onChange={e => set(e.target.checked)} style={{ width: '16px', height: '16px' }} />
                          <span style={{ fontSize: '0.85rem', fontWeight: 600 }}>{label}</span>
                        </label>
                      ))}
                    </div>
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px', marginTop: '32px', paddingTop: '24px', borderTop: '1px solid var(--border-color)' }}>
            <Button variant="ghost" onClick={() => navigate(-1)}>Cancelar</Button>
            {activeStep < 4 ? (
              <Button onClick={() => setActiveStep(s => s + 1)}>Continuar →</Button>
            ) : (
              <Button onClick={handleGuardar} loading={guardando} disabled={guardando || !consentimiento}>💾 Guardar Consulta</Button>
            )}
          </div>
        </div>

        {/* STEP 3: Evaluación Quirúrgica */}
        <div style={{ display: activeStep === 3 ? 'block' : 'none', animation: 'fadeIn 0.3s ease-out' }}>
          <h3 style={stepHeader}>4. Estudios Complementarios y Exámenes Especiales</h3>
          <div style={{ marginBottom: '32px' }}>
            <div style={{ marginBottom: '14px' }}>
                      <label style={lbl}>1. Estudios de Imagenología (Ultrasonidos/Ecos, Resonancias Magnéticas, Tomografías, Rx, etc.)</label>
                      <span style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>
                        *(Consignar tipo de estudio, fecha de realización, centro de procedencia y hallazgos/conclusiones del reporte)*
                      </span>
                      <DictableField
                        value={estudiosImagenologia}
                        onChange={setEstudiosImagenologia}
                        placeholder="Consignar tipo de estudio, fecha, centro y reporte..."
                        rows={3}
                      />
                    </div>
            
                    <div style={{ marginBottom: '14px' }}>
                      <label style={lbl}>2. Hallazgos Observados en los Estudios de Imagen / Revisión Directa de Estudios</label>
                      <span style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>
                        *(Observaciones particulares del Cirujano al evaluar personalmente las placas, discos o ecografías)*
                      </span>
                      <DictableField
                        value={hallazgosImagenDirecta}
                        onChange={setHallazgosImagenDirecta}
                        placeholder="Observaciones directas del cirujano al evaluar imágenes..."
                        rows={3}
                      />
                    </div>
            
                    <div>
                      <label style={lbl}>3. Pruebas y Exámenes Especiales / Laboratorio / Biopsias / Endoscopias</label>
                      <span style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>
                        *(Resultados de exámenes de laboratorio, marcadores tumorales, endoscopias, biopsias, electrocardiograma, evaluación cardiovascular preliminar, etc.)*
                      </span>
                      <DictableField
                        value={pruebasExamenesEspeciales}
                        onChange={setPruebasExamenesEspeciales}
                        placeholder="Resultados de laboratorio, biopsias, endoscopias, ECG, etc..."
                        rows={3}
                      />
                    </div>
          </div>
          <h3 style={stepHeader}>Procedimiento Quirúrgico Planeado</h3>
          <div style={{ marginBottom: '32px' }}>
            <div className="hce-grid-2">
                      <div>
                        <label style={lbl}>Procedimiento planeado</label>
                        <input
                          type="text"
                          value={procedimientoPlaneado}
                          onChange={e => setProcedimientoPlaneado(e.target.value)}
                          placeholder="Ej: Colecistectomía laparoscópica"
                          style={inp}
                        />
                      </div>
                      <div>
                        <label style={lbl}>Técnica anestésica</label>
                        <select value={tecnicaAnestesia} onChange={e => setTecnicaAnestesia(e.target.value)} style={sel}>
                          <option value="">Seleccionar</option>
                          {['General', 'Regional', 'Local', 'Sedacion'].map(v => (
                            <option key={v} value={v}>{v}</option>
                          ))}
                        </select>
                      </div>
                      <div>
                        <label style={lbl}>Tiempo quirúrgico estimado (minutos)</label>
                        <input
                          type="number"
                          value={tiempoQuirurgico}
                          onChange={e => setTiempoQuirurgico(e.target.value === '' ? '' : Number(e.target.value))}
                          min={5}
                          max={720}
                          placeholder="Ej: 90"
                          style={inp}
                        />
                      </div>
                    </div>
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px', marginTop: '32px', paddingTop: '24px', borderTop: '1px solid var(--border-color)' }}>
            <Button variant="ghost" onClick={() => navigate(-1)}>Cancelar</Button>
            {activeStep < 4 ? (
              <Button onClick={() => setActiveStep(s => s + 1)}>Continuar →</Button>
            ) : (
              <Button onClick={handleGuardar} loading={guardando} disabled={guardando || !consentimiento}>💾 Guardar Consulta</Button>
            )}
          </div>
        </div>

        {/* STEP 4: Diagnóstico & Plan */}
        <div style={{ display: activeStep === 4 ? 'block' : 'none', animation: 'fadeIn 0.3s ease-out' }}>
          <h3 style={stepHeader}>Diagnósticos CIE-10</h3>
          <div style={{ marginBottom: '32px' }}>
            <div className="hce-dx-row" style={{ display: 'flex', gap: '8px', marginBottom: '12px' }}>
                      <input
                        type="text"
                        value={nuevoDxCodigo}
                        onChange={e => setNuevoDxCodigo(e.target.value)}
                        placeholder="K80.2"
                        style={{ ...inp, width: '110px' }}
                        onKeyDown={e => e.key === 'Enter' && (e.preventDefault(), agregarDiagnostico())}
                      />
                      <input
                        type="text"
                        value={nuevoDxDesc}
                        onChange={e => setNuevoDxDesc(e.target.value)}
                        placeholder="Descripción diagnóstica"
                        style={{ ...inp, flex: 1 }}
                        onKeyDown={e => e.key === 'Enter' && (e.preventDefault(), agregarDiagnostico())}
                      />
                      <Button type="button" onClick={agregarDiagnostico} size="sm">Agregar</Button>
                    </div>
                    {diagnosticos.map((d, i) => (
                      <div key={i} style={{
                        display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                        padding: '8px 12px', borderRadius: 'var(--radius-md)',
                        background: i === 0 ? 'var(--primary-light)' : 'var(--bg-elevated)',
                        border: `1px solid ${i === 0 ? 'var(--primary)' : 'var(--border-color)'}`,
                        marginBottom: '6px',
                      }}>
                        <span>
                          <strong style={{ color: 'var(--primary)' }}>{d.codigo}</strong>{' '}
                          <span style={{ fontSize: '0.85rem' }}>{d.descripcion}</span>
                          {i === 0 && <span style={{ marginLeft: '8px', fontSize: '0.75rem', color: 'var(--primary)', fontWeight: 600 }}>(Principal)</span>}
                        </span>
                        <button
                          type="button"
                          onClick={() => setDiagnosticos(prev => prev.filter((_, idx) => idx !== i))}
                          style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'var(--danger)', fontWeight: 700 }}
                        >✕</button>
                      </div>
                    ))}
                    {diagnosticos.length === 0 && (
                      <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>Sin diagnósticos agregados</p>
                    )}
          </div>
          <h3 style={stepHeader}>Plan de Manejo</h3>
          <div style={{ marginBottom: '32px' }}>
            <div>
                      <DictableField
                        label="Plan terapéutico"
                        value={planManejo}
                        onChange={setPlanManejo}
                        placeholder="Describa indicaciones, medicamentos, instrucciones preoperatorias..."
                        rows={4}
                      />
                    </div>
                    <div style={{ marginTop: '12px' }}>
                      <label style={lbl}>Próxima cita (días)</label>
                      <input
                        type="number"
                        value={proximaCita}
                        onChange={e => setProximaCita(e.target.value === '' ? '' : Number(e.target.value))}
                        placeholder="Ej: 15"
                        min={1}
                        max={730}
                        style={{ ...inp, width: '160px' }}
                      />
                    </div>
          </div>
          <h3 style={stepHeader}>5. Información Adicional</h3>
          <div style={{ marginBottom: '32px' }}>
            <div>
                      <DictableField
                        label="Observaciones / Notas Adicionales"
                        value={informacionAdicional}
                        onChange={setInformacionAdicional}
                        placeholder="Ingrese cualquier información adicional relevante para el caso quirúrgico..."
                        rows={3}
                      />
                    </div>
          </div>

          {/* Validación Consentimiento Informado */}
          <div style={{
            marginTop: '24px',
            padding: '16px 20px',
            borderRadius: 'var(--radius-md)',
            background: consentimiento ? 'rgba(34, 197, 94, 0.08)' : 'rgba(239, 68, 68, 0.08)',
            border: `1px solid ${consentimiento ? 'var(--success)' : 'var(--danger)'}`,
            display: 'flex',
            alignItems: 'center',
            gap: '12px',
          }}>
            <input
              type="checkbox"
              id="consentimientoCirugiaCheck"
              checked={consentimiento}
              onChange={e => setConsentimiento(e.target.checked)}
              style={{ width: '18px', height: '18px', cursor: 'pointer' }}
            />
            <label htmlFor="consentimientoCirugiaCheck" style={{ fontSize: '0.88rem', fontWeight: 600, color: 'var(--text-primary)', cursor: 'pointer' }}>
              ✓ Se ha obtenido y validado el Consentimiento Informado quirúrgico debidamente firmado y documentado en el expediente.
            </label>
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px', marginTop: '32px', paddingTop: '24px', borderTop: '1px solid var(--border-color)' }}>
            <Button variant="ghost" onClick={() => navigate(-1)}>Cancelar</Button>
            {activeStep < 4 ? (
              <Button onClick={() => setActiveStep(s => s + 1)}>Continuar →</Button>
            ) : (
              <Button onClick={handleGuardar} loading={guardando} disabled={guardando || !consentimiento}>💾 Guardar Consulta</Button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

// ─── Estilos compartidos ──────────────────────────────────────────────────────
const lbl: React.CSSProperties = {
  display: 'block',
  fontSize: '0.78rem',
  fontWeight: 600,
  color: 'var(--text-secondary)',
  marginBottom: '6px',
  textTransform: 'uppercase',
  letterSpacing: '0.04em',
};

const subhead: React.CSSProperties = {
  fontSize: '0.9rem',
  fontWeight: 700,
  color: 'var(--text-primary)',
  marginBottom: '12px',
  borderBottom: '1px solid var(--border-color)',
  paddingBottom: '4px',
};

const sel: React.CSSProperties = {
  width: '100%',
  padding: '10px 12px',
  borderRadius: 'var(--radius-md)',
  border: '1px solid var(--border-color)',
  background: 'var(--bg-elevated)',
  color: 'var(--text-primary)',
  fontSize: '0.88rem',
};

const inp: React.CSSProperties = {
  padding: '10px 12px',
  borderRadius: 'var(--radius-md)',
  border: '1px solid var(--border-color)',
  background: 'var(--bg-elevated)',
  color: 'var(--text-primary)',
  fontSize: '0.88rem',
  width: '100%',
};

const checkLabelStyle = (active: boolean): React.CSSProperties => ({
  display: 'flex',
  alignItems: 'center',
  gap: '8px',
  padding: '8px 10px',
  borderRadius: 'var(--radius-md)',
  background: active ? 'var(--primary-light)' : 'var(--surface)',
  border: `1px solid ${active ? 'var(--primary)' : 'var(--border-color)'}`,
  cursor: 'pointer',
  transition: 'var(--transition)',
});

const btnRadioStyle = (active: boolean): React.CSSProperties => ({
  padding: '6px 16px',
  borderRadius: '20px',
  border: active ? '2px solid var(--primary)' : '1px solid var(--border-color)',
  background: active ? 'var(--primary)' : 'var(--surface)',
  color: active ? '#fff' : 'var(--text-primary)',
  fontWeight: active ? 700 : 400,
  cursor: 'pointer',
  fontSize: '0.82rem',
  transition: 'var(--transition)',
});
const stepHeader: React.CSSProperties = {
  fontSize: '1.25rem',
  fontWeight: 800,
  color: 'var(--text-primary)',
  marginBottom: '20px',
  paddingBottom: '12px',
  borderBottom: '1px solid var(--border-color)',
};
