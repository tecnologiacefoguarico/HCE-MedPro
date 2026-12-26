// frontend/src/pages/ConsultaDetallePage.tsx
import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Button, Card } from '../components/ui';
import {
  obtenerConsultaMastologia,
  obtenerConsultaCirugia,
  obtenerConsultaGinecologia,
  firmarConsultaMastologia,
  firmarConsultaCirugia,
  firmarConsultaGinecologia,
  reabrirConsultaMastologia,
  obtenerPaciente,
  obtenerReporteUrl,
  listarAdjuntosConsulta,
} from '../services/api';
import { AdjuntosUploader, AdjuntosGrid } from '../components/adjuntos';
import type { AdjuntoConsulta } from '../types';
import {
  AlertTriangle,
  CheckCircle,
  FileDown,
  Lock,
  Unlock,
  Edit3,
  ArrowLeft,
} from 'lucide-react';

export const ConsultaDetallePage: React.FC = () => {
  const { idPaciente, especialidad, idConsulta } = useParams<{
    idPaciente: string;
    especialidad: 'mastologia' | 'cirugia' | 'ginecologia';
    idConsulta: string;
  }>();
  const navigate = useNavigate();

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [consulta, setConsulta] = useState<any>(null);
  const [paciente, setPaciente] = useState<any>(null);

  // Adjuntos
  const [adjuntos, setAdjuntos] = useState<AdjuntoConsulta[]>([]);

  // Firma
  const [informeFinalText, setInformeFinalText] = useState('');
  const [firmando, setFirmando] = useState(false);
  const [firmaExito, setFirmaExito] = useState(false);

  const cargarAdjuntos = useCallback(async () => {
    if (!idConsulta) return;
    try {
      const data = await listarAdjuntosConsulta(idConsulta);
      setAdjuntos(data as unknown as AdjuntoConsulta[]);
    } catch {
      setAdjuntos([]);
    }
  }, [idConsulta]);

  const cargarDatos = useCallback(async () => {
    if (!idConsulta || !idPaciente || !especialidad) return;
    setLoading(true);
    setError('');
    try {
      const pac = await obtenerPaciente(idPaciente);
      setPaciente(pac);

      let consData;
      if (especialidad === 'mastologia') {
        consData = await obtenerConsultaMastologia(idConsulta);
      } else if (especialidad === 'cirugia') {
        consData = await obtenerConsultaCirugia(idConsulta);
      } else {
        consData = await obtenerConsultaGinecologia(idConsulta);
      }
      setConsulta(consData);
      
      if (consData.informe_generado) {
        setInformeFinalText(consData.informe_generado as string);
      } else {
        setInformeFinalText(
          `INFORME MÉDICO DE CONSULTA DE ${especialidad.toUpperCase()}\n` +
          `Fecha de evaluación: ${new Date(consData.fecha_consulta as string).toLocaleString('es-CO')}\n` +
          `Paciente: ${pac.apellidos}, ${pac.nombres}\n` +
          `Identificación: ${pac.tipo_documento} ${pac.cedula_identidad}\n\n` +
          `MOTIVO DE CONSULTA:\n${consData.motivo_consulta}\n\n` +
          `PLAN DE MANEJO:\n${consData.plan_manejo || 'No registrado'}\n`
        );
      }

      cargarAdjuntos();
    } catch (e: any) {
      console.error('Error cargando detalle de consulta:', e);
      setError(e.message || 'Error al cargar los datos de la consulta');
    } finally {
      setLoading(false);
    }
  }, [idPaciente, idConsulta, especialidad, cargarAdjuntos]);

  useEffect(() => {
    cargarDatos();
  }, [cargarDatos]);

  const handleDescargarPDF = () => {
    if (!idConsulta || !consulta) return;
    const url = obtenerReporteUrl(consulta.especialidad, idConsulta);
    // Abrir descarga en pestaña nueva
    window.open(url, '_blank');
  };

  const handleFirmar = async () => {
    if (!idConsulta || !especialidad) return;
    if (!informeFinalText.trim()) {
      setError('Debe incluir un texto de informe final antes de firmar.');
      return;
    }

    setFirmando(true);
    setError('');
    try {
      if (especialidad === 'mastologia') {
        await firmarConsultaMastologia(idConsulta, informeFinalText);
      } else if (especialidad === 'cirugia') {
        await firmarConsultaCirugia(idConsulta, informeFinalText);
      } else {
        await firmarConsultaGinecologia(idConsulta, informeFinalText);
      }
      setFirmaExito(true);
      // Recargar consulta
      let consData;
      if (especialidad === 'mastologia') {
        consData = await obtenerConsultaMastologia(idConsulta);
      } else if (especialidad === 'cirugia') {
        consData = await obtenerConsultaCirugia(idConsulta);
      } else {
        consData = await obtenerConsultaGinecologia(idConsulta);
      }
      setConsulta(consData);
    } catch (e: any) {
      setError(e.message || 'Error al firmar digitalmente la consulta');
    } finally {
      setFirmando(false);
    }
  };

  const handleReabrirConsulta = async () => {
    if (!idConsulta) return;
    if (!window.confirm('¿Desea reabrir esta consulta para modificarla y actualizar los nuevos campos? El estado volverá a borrador.')) {
      return;
    }
    try {
      await reabrirConsultaMastologia(idConsulta);
      navigate(`/pacientes/${idPaciente}/consultas/mastologia/${idConsulta}/editar`);
    } catch (err: any) {
      setError(err.message || 'Error al reabrir la consulta');
    }
  };

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: '60px', color: 'var(--text-secondary)' }}>
        <div className="spinner" style={{ margin: '0 auto 16px' }} />
        Cargando datos de la consulta...
      </div>
    );
  }

  if (error && !consulta) {
    return (
      <Card>
        <div style={{ textAlign: 'center', padding: '40px', color: 'var(--text-secondary)' }}>
          <AlertTriangle size={48} color="var(--danger)" style={{ opacity: 0.8, marginBottom: '12px' }} />
          <p>{error}</p>
          <Button variant="ghost" onClick={() => navigate(-1)} style={{ marginTop: '12px' }}>
            Volver
          </Button>
        </div>
      </Card>
    );
  }

  const esMastologia = especialidad === 'mastologia';
  const esCirugia = especialidad === 'cirugia';
  const esGinecologia = especialidad === 'ginecologia';

  return (
    <div style={{ maxWidth: 1000, margin: '0 auto', paddingBottom: '60px' }}>
      {/* Header Navegación */}
      <div className="hce-toolbar-wrap" style={{ marginBottom: '20px' }}>
        <Button variant="ghost" onClick={() => navigate(`/pacientes/${idPaciente}`)} style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
          <ArrowLeft size={16} /> Volver al Expediente
        </Button>
        
        <div className="hce-filter-bar" style={{ alignItems: 'center' }}>
          <Button variant="secondary" onClick={handleDescargarPDF} style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <FileDown size={16} /> Descargar PDF
          </Button>

          {esMastologia && !consulta?.informe_firmado && (
            <Button
              variant="primary"
              onClick={() => navigate(`/pacientes/${idPaciente}/consultas/mastologia/${idConsulta}/editar`)}
              style={{ display: 'flex', alignItems: 'center', gap: '6px', background: 'var(--primary)' }}
            >
              <Edit3 size={16} /> Editar Consulta
            </Button>
          )}

          {esMastologia && consulta?.informe_firmado && (
            <Button
              variant="secondary"
              onClick={handleReabrirConsulta}
              style={{ display: 'flex', alignItems: 'center', gap: '6px', color: '#b45309', borderColor: '#fde68a', background: '#fefce8' }}
            >
              <Unlock size={16} /> Reabrir para Modificar
            </Button>
          )}
        </div>
      </div>

      {error && (
        <div style={{ marginBottom: '16px', padding: '12px 16px', borderRadius: 'var(--radius-md)', background: 'var(--danger-light)', border: '1px solid var(--danger)', color: 'var(--danger)', display: 'flex', gap: '8px', alignItems: 'center' }}>
          <AlertTriangle size={18} /> {error}
        </div>
      )}

      {firmaExito && (
        <div style={{ marginBottom: '16px', padding: '12px 16px', borderRadius: 'var(--radius-md)', background: 'var(--success-light)', border: '1px solid var(--success)', color: 'var(--success)', display: 'flex', gap: '8px', alignItems: 'center' }}>
          <CheckCircle size={18} /> Consulta firmada digitalmente y cerrada de manera irreversible.
        </div>
      )}

      {/* Encabezado General */}
      <Card bodyStyle={{ padding: '24px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '16px' }}>
          <div>
            <span style={{
              fontSize: '0.75rem',
              fontWeight: 800,
              textTransform: 'uppercase',
              color: esMastologia ? 'var(--primary)' : esCirugia ? 'var(--accent)' : '#f97316',
              background: esMastologia ? 'var(--primary-light)' : esCirugia ? 'var(--accent-light)' : '#f9731620',
              padding: '4px 8px',
              borderRadius: '4px'
            }}>
              Consulta de {consulta.especialidad}
            </span>
            <h2 style={{ fontSize: '1.4rem', fontWeight: 800, marginTop: '8px' }}>
              {consulta.tipo_consulta}
            </h2>
            <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', marginTop: '4px' }}>
              Fecha: {new Date(consulta.fecha_consulta).toLocaleString('es-CO')}
            </p>
          </div>

          <div style={{ textAlign: 'right' }}>
            <div style={{ fontSize: '0.9rem', fontWeight: 700 }}>
              {paciente?.apellidos}, {paciente?.nombres}
            </div>
            <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginTop: '2px' }}>
              Expediente: {paciente?.nro_expediente} · Cédula: {paciente?.cedula_identidad}
            </div>
            <div style={{ marginTop: '8px' }}>
              <span style={{
                fontSize: '0.8rem',
                fontWeight: 700,
                color: consulta.informe_firmado ? 'var(--success)' : 'var(--warning)',
                background: consulta.informe_firmado ? 'var(--success-light)' : 'var(--warning-light)',
                padding: '4px 10px',
                borderRadius: '20px',
                display: 'inline-flex',
                alignItems: 'center',
                gap: '4px'
              }}>
                {consulta.informe_firmado ? <Lock size={12} /> : null}
                {consulta.informe_firmado ? 'Firmado' : 'Borrador'}
              </span>
            </div>
          </div>
        </div>

        <div style={{ marginTop: '20px', borderTop: '1px solid var(--border-color)', paddingTop: '16px' }}>
          <h4 style={lbl}>Motivo de la Consulta</h4>
          <p style={{ whiteSpace: 'pre-wrap', fontSize: '0.95rem', color: 'var(--text-primary)' }}>
            {consulta.motivo_consulta}
          </p>
        </div>

        {consulta.enfermedad_actual && (
          <div style={{ marginTop: '16px', borderTop: '1px dashed var(--border-color)', paddingTop: '12px' }}>
            <h4 style={lbl}>Enfermedad Actual</h4>
            <p style={{ whiteSpace: 'pre-wrap', fontSize: '0.95rem', color: 'var(--text-primary)' }}>
              {consulta.enfermedad_actual}
            </p>
          </div>
        )}
      </Card>

      {/* DETALLES DE MASTOLOGÍA */}
      {esMastologia && (
        <div style={{ marginTop: '20px' }}>
          <div className="hce-grid-2" style={{ gap: '20px' }}>
            <Card title="Antecedentes Gineco-Obstétricos">
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                <DataField label="Menarquía" value={consulta.menarquia ? `${consulta.menarquia} años` : '—'} />
                <DataField label="Gesta / Para / Abortos / Cesáreas" value={`G${consulta.gesta ?? 0} P${consulta.para ?? 0} A${consulta.abortos ?? 0} C${consulta.cesareas ?? 0}`} />
                <DataField label="Menopausia" value={consulta.menopausia ? `Sí (a los ${consulta.edad_menopausia || '—'} años)` : 'No'} />
                <DataField label="Lactancia" value={consulta.lactancia ? `Sí (${consulta.meses_lactancia || '—'} meses)` : 'No'} />
                <DataField label="Anticonceptivos" value={consulta.uso_anticonceptivos ? `Sí (${consulta.tipo_anticonceptivo || '—'})` : 'No'} />
                <DataField label="Terapia Hormonal" value={consulta.terapia_hormonal ? 'Sí' : 'No'} />
              </div>
              <div style={{ marginTop: '14px', borderTop: '1px solid var(--border-color)', paddingTop: '10px' }}>
                <div style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '8px' }}>
                  Antecedentes Familiares Oncológicos
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr', gap: '8px' }}>
                  <DataField
                    label="Cáncer de mama en familiares directos (1.º y 2.º grado)"
                    value={
                      consulta.cancer_mama_familiar === true
                        ? `Sí ${consulta.parentesco_edad_cancer_mama ? `(${consulta.parentesco_edad_cancer_mama})` : ''}`
                        : consulta.cancer_mama_familiar === false
                        ? 'No'
                        : 'No registrado'
                    }
                  />
                  <DataField
                    label="Cáncer de ovario, páncreas o próstata en la familia"
                    value={
                      consulta.cancer_ovario_pancreas_prostata_familiar === true
                        ? 'Sí'
                        : consulta.cancer_ovario_pancreas_prostata_familiar === false
                        ? 'No'
                        : 'No registrado'
                    }
                  />
                </div>
              </div>
            </Card>
            <Card title="Clasificación BI-RADS">
              <div style={{ display: 'flex', gap: '20px', marginBottom: '16px' }}>
                <div style={{ flex: 1, padding: '12px', borderRadius: 'var(--radius-md)', background: 'var(--bg-elevated)', border: '1px solid var(--border-color)', textAlign: 'center' }}>
                  <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Mama Derecha</div>
                  <div style={{ fontSize: '1.8rem', fontWeight: 900, color: 'var(--primary)', marginTop: '4px' }}>
                    {consulta.birads_derecha || '—'}
                  </div>
                </div>
                <div style={{ flex: 1, padding: '12px', borderRadius: 'var(--radius-md)', background: 'var(--bg-elevated)', border: '1px solid var(--border-color)', textAlign: 'center' }}>
                  <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Mama Izquierda</div>
                  <div style={{ fontSize: '1.8rem', fontWeight: 900, color: 'var(--primary)', marginTop: '4px' }}>
                    {consulta.birads_izquierda || '—'}
                  </div>
                </div>
              </div>
              <DataField label="Justificación Clínica" value={consulta.justificacion_birads || '—'} />
              {consulta.nota_adicional_birads && (
                <div style={{ marginTop: '12px', borderTop: '1px solid var(--border-color)', paddingTop: '10px' }}>
                  <DataField label="Nota Adicional" value={consulta.nota_adicional_birads} />
                </div>
              )}
            </Card>
          </div>

          {(consulta.eco_mamario || consulta.mamografia) && (
            <div style={{ marginTop: '20px' }}>
              <Card title="Estudios Complementarios y Exámenes Especiales">
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
                  <DataField label="Eco Mamario" value={consulta.eco_mamario || '—'} />
                  <DataField label="Mamografía" value={consulta.mamografia || '—'} />
                </div>
              </Card>
            </div>
          )}

          {(consulta.mastograma_data?.mama_derecha?.observacion_adicional || consulta.mastograma_data?.mama_izquierda?.observacion_adicional) && (
            <div style={{ marginTop: '20px' }}>
              <Card title="Observaciones del Examen Físico (Mastograma)">
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
                  <DataField label="Obs. Mama Derecha" value={consulta.mastograma_data?.mama_derecha?.observacion_adicional || '—'} />
                  <DataField label="Obs. Mama Izquierda" value={consulta.mastograma_data?.mama_izquierda?.observacion_adicional || '—'} />
                </div>
              </Card>
            </div>
          )}

          <div className="hce-grid-2" style={{ gap: '20px', marginTop: '20px' }}>
            <Card title="Estadificación TNM (AJCC 8va)">
              <div style={{ display: 'flex', gap: '12px', marginBottom: '16px' }}>
                <div style={{ flex: 1, textAlign: 'center', padding: '8px', borderRight: '1px solid var(--border-color)' }}>
                  <div style={{ fontSize: '0.7rem', color: 'var(--text-secondary)' }}>T (Tumor)</div>
                  <div style={{ fontSize: '1.3rem', fontWeight: 800 }}>{consulta.tnm_t || '—'}</div>
                </div>
                <div style={{ flex: 1, textAlign: 'center', padding: '8px', borderRight: '1px solid var(--border-color)' }}>
                  <div style={{ fontSize: '0.7rem', color: 'var(--text-secondary)' }}>N (Nódulos)</div>
                  <div style={{ fontSize: '1.3rem', fontWeight: 800 }}>{consulta.tnm_n || '—'}</div>
                </div>
                <div style={{ flex: 1, textAlign: 'center', padding: '8px' }}>
                  <div style={{ fontSize: '0.7rem', color: 'var(--text-secondary)' }}>M (Metástasis)</div>
                  <div style={{ fontSize: '1.3rem', fontWeight: 800 }}>{consulta.tnm_m || '—'}</div>
                </div>
              </div>
              <div style={{ background: 'var(--primary-light)', color: 'var(--primary)', padding: '10px', borderRadius: 'var(--radius-md)', fontWeight: 800, textAlign: 'center' }}>
                Estadio Clínico: {consulta.estadio_clinico || '—'}
              </div>
            </Card>
            <Card title="Inmunohistoquímica (Biopsia)">
              {consulta.inmunohistoquimica ? (
                <div>
                  <table style={{ width: '100%', fontSize: '0.85rem' }}>
                    <tbody>
                      <tr><td style={{ padding: '6px 0', fontWeight: 600 }}>RE:</td><td>{consulta.inmunohistoquimica.receptor_estrogeno?.resultado || '—'} ({consulta.inmunohistoquimica.receptor_estrogeno?.porcentaje || 0}%)</td></tr>
                      <tr><td style={{ padding: '6px 0', fontWeight: 600 }}>RP:</td><td>{consulta.inmunohistoquimica.receptor_progesterona?.resultado || '—'} ({consulta.inmunohistoquimica.receptor_progesterona?.porcentaje || 0}%)</td></tr>
                      <tr><td style={{ padding: '6px 0', fontWeight: 600 }}>HER2/neu:</td><td>{consulta.inmunohistoquimica.her2_neu?.resultado || '—'} {consulta.inmunohistoquimica.her2_neu?.fish ? `(FISH: ${consulta.inmunohistoquimica.her2_neu.fish})` : ''}</td></tr>
                      <tr><td style={{ padding: '6px 0', fontWeight: 600 }}>Ki-67:</td><td>{consulta.inmunohistoquimica.ki67 !== undefined ? `${consulta.inmunohistoquimica.ki67}%` : '—'}</td></tr>
                      <tr><td style={{ padding: '6px 0', fontWeight: 600 }}>Grado:</td><td>{consulta.inmunohistoquimica.grado_histologico || '—'}</td></tr>
                    </tbody>
                  </table>
                  <div style={{ marginTop: '12px', background: 'var(--bg-elevated)', border: '1px solid var(--primary)', padding: '8px', borderRadius: 'var(--radius-md)', fontWeight: 700, textAlign: 'center', fontSize: '0.85rem' }}>
                    Subtipo: {consulta.inmunohistoquimica.subtipo_molecular_calculado || '—'}
                  </div>
                </div>
              ) : (
                <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>Sin datos de IHQ.</p>
              )}
            </Card>
          </div>
        </div>
      )}

      {/* DETALLES DE CIRUGÍA GENERAL */}
      {esCirugia && (
        <div style={{ marginTop: '20px' }}>
          <div className="hce-grid-split-rev">
            <Card title="Signos Vitales y Antropometría">
              <div className="hce-grid-3">
                <DataField label="Presión Arterial" value={consulta.presion_arterial || '—'} />
                <DataField label="Frec. Cardíaca" value={consulta.frecuencia_cardiaca ? `${consulta.frecuencia_cardiaca} lpm` : '—'} />
                <DataField label="Frec. Respiratoria" value={consulta.frecuencia_respiratoria ? `${consulta.frecuencia_respiratoria} rpm` : '—'} />
                <DataField label="Temperatura" value={consulta.temperatura ? `${consulta.temperatura} °C` : '—'} />
                <DataField label="Saturación O₂" value={consulta.saturacion_o2 ? `${consulta.saturacion_o2}%` : '—'} />
                <DataField label="Peso / Talla" value={consulta.peso_kg ? `${consulta.peso_kg} kg / ${consulta.talla_cm} cm` : '—'} />
              </div>
              {consulta.imc && (
                <div style={{ marginTop: '12px', background: 'var(--bg-elevated)', padding: '8px', borderRadius: 'var(--radius-md)', fontWeight: 700, fontSize: '0.85rem' }}>
                  IMC: {consulta.imc} kg/m²
                </div>
              )}
            </Card>
            <Card title="Escala ASA (Riesgo Anestésico)">
              <div style={{ padding: '12px', borderRadius: 'var(--radius-md)', background: 'var(--accent-light)', border: '1px solid var(--accent)', textAlign: 'center', marginBottom: '12px' }}>
                <div style={{ fontSize: '1.6rem', fontWeight: 900, color: 'var(--accent)' }}>{consulta.asa || '—'}</div>
              </div>
              <DataField label="Justificación" value={consulta.justificacion_asa || '—'} />
            </Card>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: '0.9fr 1.1fr', gap: '20px', marginTop: '20px' }}>
            <Card title="Índice de Charlson">
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px', marginBottom: '12px' }}>
                <div style={{ padding: '8px', background: 'var(--bg-elevated)', borderRadius: 'var(--radius-md)', textAlign: 'center' }}>
                  <div style={{ fontSize: '0.7rem', color: 'var(--text-secondary)' }}>Score</div>
                  <div style={{ fontSize: '1.4rem', fontWeight: 800, color: 'var(--primary)' }}>{consulta.charlson_score ?? 0}</div>
                </div>
                <div style={{ padding: '8px', background: 'var(--bg-elevated)', borderRadius: 'var(--radius-md)', textAlign: 'center' }}>
                  <div style={{ fontSize: '0.7rem', color: 'var(--text-secondary)' }}>Mortalidad 10a</div>
                  <div style={{ fontSize: '1.1rem', fontWeight: 800, color: 'var(--danger)' }}>{consulta.charlson_mortalidad_10a || '—'}</div>
                </div>
              </div>
              {consulta.charlson_comorbilidades?.length > 0 && (
                <div>
                  <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-secondary)', textTransform: 'uppercase', marginBottom: '4px' }}>Comorbilidades:</div>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px' }}>
                    {consulta.charlson_comorbilidades.map((c: string) => (
                      <span key={c} style={{ fontSize: '0.7rem', padding: '2px 6px', background: 'var(--bg-elevated)', borderRadius: '4px', border: '1px solid var(--border-color)' }}>{c.replace(/_/g, ' ')}</span>
                    ))}
                  </div>
                </div>
              )}
            </Card>
            <Card title="Examen Abdominal">
              {consulta.examen_abdominal ? (
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px', fontSize: '0.85rem' }}>
                  <DataField label="Inspección" value={consulta.examen_abdominal.inspeccion || '—'} />
                  <DataField label="Ruidos Hidroaéreos" value={consulta.examen_abdominal.ruidos_hidroaereos || '—'} />
                  <DataField label="Palpación Superficial" value={consulta.examen_abdominal.palpacion_superficial || '—'} />
                  <DataField label="Palpación Profunda" value={consulta.examen_abdominal.palpacion_profunda || '—'} />
                  {consulta.examen_abdominal.cuadrantes_dolorosos?.length > 0 && (
                    <div style={{ gridColumn: 'span 2', marginTop: '6px' }}>
                      <label style={{ fontSize: '0.7rem', fontWeight: 600, color: 'var(--danger)', textTransform: 'uppercase' }}>Dolor en:</label>
                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px', marginTop: '2px' }}>
                        {consulta.examen_abdominal.cuadrantes_dolorosos.map((c: string) => (
                          <span key={c} style={{ fontSize: '0.7rem', padding: '2px 6px', background: 'var(--danger-light)', color: 'var(--danger)', borderRadius: '4px', fontWeight: 600 }}>{c}</span>
                        ))}
                      </div>
                    </div>
                  )}
                  {consulta.examen_abdominal.signos_peritoneales && (
                    <div style={{ gridColumn: 'span 2', marginTop: '6px', borderTop: '1px solid var(--border-color)', paddingTop: '6px' }}>
                      <label style={{ fontSize: '0.7rem', fontWeight: 600, color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Signos peritoneales +:</label>
                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px', marginTop: '2px' }}>
                        {Object.entries(consulta.examen_abdominal.signos_peritoneales).filter((e) => e[1]).map(([k]) => (
                          <span key={k} style={{ fontSize: '0.7rem', padding: '2px 6px', background: 'var(--warning-light)', color: 'var(--warning)', borderRadius: '4px', fontWeight: 600 }}>{k.charAt(0).toUpperCase() + k.slice(1)}</span>
                        ))}
                        {Object.values(consulta.examen_abdominal.signos_peritoneales).every(v => !v) && <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Ninguno</span>}
                      </div>
                    </div>
                  )}
                </div>
              ) : (
                <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>Sin examen abdominal.</p>
              )}
            </Card>
          </div>
          <div style={{ marginTop: '20px' }}>
            <Card title="Procedimiento Quirúrgico Planeado">
              <div className="hce-grid-4">
                <DataField label="Procedimiento" value={consulta.procedimiento_planeado || '—'} />
                <DataField label="Anestesia" value={consulta.tecnica_anestesia || '—'} />
                <DataField label="Tiempo Estimado" value={consulta.tiempo_quirurgico_min ? `${consulta.tiempo_quirurgico_min} min` : '—'} />
                <DataField label="Consentimiento" value={consulta.consentimiento_firmado ? '✅ Firmado' : '❌ Pendiente'} />
              </div>
            </Card>
          </div>
        </div>
      )}

      {/* DETALLES DE GINECOLOGÍA Y OBSTETRICIA */}
      {esGinecologia && (
        <div style={{ marginTop: '20px' }}>
          {/* Card de Antecedentes Personales, Quirúrgicos e Informática Médica */}
          <div style={{ marginBottom: '20px' }}>
            <Card
              title="1. Antecedentes Personales, Quirúrgicos e Informática Médica"
              actions={
                <span
                  style={{
                    display: 'inline-flex',
                    alignItems: 'center',
                    gap: '6px',
                    padding: '3px 10px',
                    borderRadius: '999px',
                    background: 'rgba(56, 189, 248, 0.12)',
                    border: '1px solid rgba(56, 189, 248, 0.3)',
                    color: 'var(--primary, #38bdf8)',
                    fontSize: '0.74rem',
                    fontWeight: 700,
                  }}
                >
                  <span style={{ width: '6px', height: '6px', borderRadius: '50%', background: 'var(--primary, #38bdf8)' }} />
                  HL7 / FHIR R4 Compatible
                </span>
              }
            >
              <div className="hce-grid-2" style={{ marginBottom: '16px' }}>
                <DataField
                  label="Patologías Crónicas Relevantes"
                  value={consulta.antecedentes_personales?.patologias_cronicas_relevantes || 'No refiere patologías crónicas'}
                />
                <DataField
                  label="Alergias (Fármacos / Látex / Otros)"
                  value={
                    consulta.antecedentes_personales?.alergias?.niega
                      ? '✓ Niega alergias medicamentosas y a látex'
                      : consulta.antecedentes_personales?.alergias?.detalle
                      ? `⚠️ ${consulta.antecedentes_personales.alergias.detalle}`
                      : 'No registradas'
                  }
                />
                <DataField
                  label="Antecedentes Quirúrgicos Pélvicos/Abdominales"
                  value={consulta.antecedentes_personales?.quirurgicos_pelvicos_abdominales || 'No refiere cirugías pélvicas o abdominales previas'}
                />
                <div>
                  <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginBottom: '4px' }}>
                    Riesgo Adherencial Estimado
                  </div>
                  {consulta.antecedentes_personales?.riesgo_adherencial_estimado ? (
                    <span
                      style={{
                        display: 'inline-block',
                        padding: '4px 12px',
                        borderRadius: '6px',
                        fontWeight: 800,
                        fontSize: '0.82rem',
                        background:
                          consulta.antecedentes_personales.riesgo_adherencial_estimado === 'Alto'
                            ? 'rgba(239, 68, 68, 0.15)'
                            : consulta.antecedentes_personales.riesgo_adherencial_estimado === 'Moderado'
                            ? 'rgba(245, 158, 11, 0.15)'
                            : 'rgba(34, 197, 94, 0.15)',
                        color:
                          consulta.antecedentes_personales.riesgo_adherencial_estimado === 'Alto'
                            ? 'var(--danger, #ef4444)'
                            : consulta.antecedentes_personales.riesgo_adherencial_estimado === 'Moderado'
                            ? '#f59e0b'
                            : 'var(--success, #22c55e)',
                        border: `1px solid ${
                          consulta.antecedentes_personales.riesgo_adherencial_estimado === 'Alto'
                            ? 'rgba(239, 68, 68, 0.4)'
                            : consulta.antecedentes_personales.riesgo_adherencial_estimado === 'Moderado'
                            ? 'rgba(245, 158, 11, 0.4)'
                            : 'rgba(34, 197, 94, 0.4)'
                        }`,
                      }}
                    >
                      {consulta.antecedentes_personales.riesgo_adherencial_estimado}
                    </span>
                  ) : (
                    <span style={{ color: 'var(--text-secondary)' }}>No estimado</span>
                  )}
                </div>
              </div>

              <div className="hce-grid-2" style={{ borderTop: '1px solid var(--border-color)', paddingTop: '16px' }}>
                <DataField
                  label="Preferencia de Abordaje Quirúrgico"
                  value={
                    consulta.preferencia_abordaje_quirurgico
                      ? `${consulta.preferencia_abordaje_quirurgico} (Evidencia SEGO 2026)`
                      : consulta.antecedentes_personales?.preferencia_abordaje_quirurgico
                      ? `${consulta.antecedentes_personales.preferencia_abordaje_quirurgico} (Evidencia SEGO 2026)`
                      : 'No especificada'
                  }
                />
                <DataField
                  label="Procedimientos Previos"
                  value={consulta.antecedentes_personales?.procedimientos_previos || 'No refiere procedimientos ginecológicos previos'}
                />
              </div>

              <div
                style={{
                  marginTop: '14px',
                  padding: '8px 12px',
                  borderRadius: '8px',
                  background: 'rgba(56, 189, 248, 0.06)',
                  border: '1px solid rgba(56, 189, 248, 0.2)',
                  fontSize: '0.78rem',
                  color: 'var(--text-secondary)',
                }}
              >
                <strong>Nota de Interoperabilidad:</strong> Registro compatible con estándares HL7/FHIR R4 para intercambio clínico (AllergyIntolerance, Condition, Procedure).
              </div>
            </Card>
          </div>

          <div className="hce-grid-2" style={{ gap: '20px' }}>
            <Card title="Antecedentes Gineco-Obstétricos">
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
                <DataField label="Menarquía" value={consulta.menarquia ? `${consulta.menarquia} años` : '—'} />
                <DataField label="Fórmula Obstétrica" value={`G${consulta.gesta ?? 0} P${consulta.para ?? 0} A${consulta.abortos ?? 0} C${consulta.cesareas ?? 0} HV${consulta.hijos_vivos ?? 0}`} />
                <DataField label="Ciclos Menstruales" value={consulta.ciclos_menstruales || '—'} />
                <DataField label="FUM" value={consulta.fum ? new Date(consulta.fum).toLocaleDateString('es-CO') : '—'} />
                <DataField label="Método Anticonceptivo" value={consulta.metodo_anticonceptivo || '—'} />
                <DataField label="Vacunación VPH" value={consulta.vacunacion_vph ? `Sí (${consulta.dosis_vph || '—'} dosis)` : 'No'} />
              </div>
              {consulta.citologia_vph_hallazgo && (
                <div style={{ marginTop: '10px', borderTop: '1px solid var(--border-color)', paddingTop: '10px' }}>
                  <DataField label="Citología/HPV Hallazgo" value={consulta.citologia_vph_hallazgo} />
                </div>
              )}
            </Card>
            <Card title="Signos Vitales y O-RADS / FIGO">
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px', marginBottom: '12px' }}>
                <DataField label="PA" value={consulta.pa_sistolica ? `${consulta.pa_sistolica}/${consulta.pa_diastolica}` : '—'} />
                <DataField label="FC" value={consulta.frecuencia_cardiaca ? `${consulta.frecuencia_cardiaca} lpm` : '—'} />
                <DataField label="Peso / Talla" value={consulta.peso_kg ? `${consulta.peso_kg} kg / ${consulta.talla_cm} cm` : '—'} />
                <DataField label="IMC" value={consulta.imc ? `${consulta.imc} kg/m²` : '—'} />
              </div>
              <div style={{ borderTop: '1px solid var(--border-color)', paddingTop: '12px' }}>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
                  <div style={{ padding: '10px', background: '#f9731620', borderRadius: 'var(--radius-md)', textAlign: 'center', border: '1px solid #f97316' }}>
                    <div style={{ fontSize: '0.7rem', fontWeight: 600, color: 'var(--text-secondary)', textTransform: 'uppercase' }}>O-RADS MR</div>
                    <div style={{ fontSize: '1.6rem', fontWeight: 900, color: '#f97316' }}>{consulta.orads_mr_score || '—'}</div>
                  </div>
                  <div style={{ padding: '10px', background: 'var(--bg-elevated)', borderRadius: 'var(--radius-md)', textAlign: 'center' }}>
                    <div style={{ fontSize: '0.7rem', fontWeight: 600, color: 'var(--text-secondary)', textTransform: 'uppercase' }}>FIGO Miometrial</div>
                    <div style={{ fontSize: '1.2rem', fontWeight: 800 }}>{consulta.figo_invasion_miometrial || '—'}</div>
                    {consulta.figo_invasion_estromal_cervical && <div style={{ fontSize: '0.75rem', color: 'var(--danger)', fontWeight: 600, marginTop: '4px' }}>Inv. estromal cervical +</div>}
                  </div>
                </div>
              </div>
            </Card>
          </div>
          <div className="hce-grid-2" style={{ gap: '20px', marginTop: '20px' }}>
            {consulta.examen_pelvico && (() => {
              const ep = consulta.examen_pelvico;
              const hallazgosList = Array.isArray(ep.hallazgos) ? ep.hallazgos : Array.isArray(ep) ? ep : [];
              
              const ZONAS_NOMBRES: Record<string, { label: string; color: string }> = {
                uterino: { label: 'Cuerpo Uterino', color: '#e11d48' },
                endometrio: { label: 'Cavidad Endometrial', color: '#f43f5e' },
                anexo_der: { label: 'Anexo Derecho', color: '#06b6d4' },
                anexo_izq: { label: 'Anexo Izquierdo', color: '#06b6d4' },
                fondo_saco: { label: 'Fondo de Saco Douglas', color: '#f59e0b' },
                cervix: { label: 'Cérvix (OCE)', color: '#c026d3' },
                vagina: { label: 'Canal Vaginal', color: '#8b5cf6' },
                genitales_ext: { label: 'Genitales Externos / Vulva', color: '#ec4899' },
              };

              return (
                <Card title="Examen Pélvico e Inspección">
                  {hallazgosList.length > 0 ? (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                      {hallazgosList.map((h: any, idx: number) => {
                        const info = ZONAS_NOMBRES[h.localizacion] || { label: h.localizacion, color: 'var(--primary)' };
                        const sevColor = h.severidad === 'Leve' ? '#22c55e' : h.severidad === 'Severo' ? '#ef4444' : '#f59e0b';
                        return (
                          <div key={h.id || idx} style={{
                            padding: '10px 14px',
                            borderRadius: '8px',
                            background: 'var(--surface)',
                            borderLeft: `4px solid ${info.color}`,
                            borderTop: '1px solid var(--border-color)',
                            borderRight: '1px solid var(--border-color)',
                            borderBottom: '1px solid var(--border-color)',
                            fontSize: '0.85rem'
                          }}>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap', marginBottom: '4px' }}>
                              <strong style={{ color: info.color }}>{h.tipo}</strong>
                              <span style={{ fontSize: '0.72rem', padding: '1px 8px', borderRadius: '12px', background: `${info.color}18`, color: info.color, fontWeight: 700 }}>
                                {info.label}
                              </span>
                              {h.tamano_mm && (
                                <span style={{ fontSize: '0.72rem', padding: '1px 6px', borderRadius: '4px', background: 'var(--bg-elevated)', color: 'var(--text-secondary)', fontWeight: 600 }}>
                                  {h.tamano_mm} mm
                                </span>
                              )}
                              {h.severidad && (
                                <span style={{ fontSize: '0.7rem', padding: '1px 6px', borderRadius: '4px', background: `${sevColor}18`, color: sevColor, fontWeight: 700 }}>
                                  {h.severidad}
                                </span>
                              )}
                            </div>
                            <div style={{ color: 'var(--text-primary)', fontSize: '0.82rem' }}>
                              {h.descripcion}
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  ) : (
                    <pre style={{ fontSize: '0.85rem', whiteSpace: 'pre-wrap', color: 'var(--text-primary)' }}>{JSON.stringify(ep, null, 2)}</pre>
                  )}
                </Card>
              );
            })()}
            {consulta.ecografia && (
              <Card title="Ecografía / Doppler">
                <pre style={{ fontSize: '0.85rem', whiteSpace: 'pre-wrap', color: 'var(--text-primary)' }}>{JSON.stringify(consulta.ecografia, null, 2)}</pre>
              </Card>
            )}
            {consulta.endometriosis && (
              <Card title="Endometriosis / Adenomiosis">
                <pre style={{ fontSize: '0.85rem', whiteSpace: 'pre-wrap', color: 'var(--text-primary)' }}>{JSON.stringify(consulta.endometriosis, null, 2)}</pre>
              </Card>
            )}
            {consulta.salud_sexual && (
              <Card title="Salud Sexual (SEGO 2026)">
                <pre style={{ fontSize: '0.85rem', whiteSpace: 'pre-wrap', color: 'var(--text-primary)' }}>{JSON.stringify(consulta.salud_sexual, null, 2)}</pre>
              </Card>
            )}
          </div>

          {/* Examen Mamario (Mastograma) y Estudios Complementarios en Ginecología */}
          {(consulta.examen_mamario || consulta.estudios_complementarios) && (
            <div style={{ display: 'grid', gridTemplateColumns: consulta.examen_mamario && consulta.estudios_complementarios ? '1fr 1fr' : '1fr', gap: '20px', marginTop: '20px' }}>
              {consulta.examen_mamario && (
                <Card title="Examen Físico Mamario (Mastograma)">
                  <div className="hce-grid-2">
                    {/* Mama Derecha */}
                    <div style={{ padding: '12px', background: 'var(--surface)', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)' }}>
                      <div style={{ fontWeight: 700, color: 'var(--primary)', marginBottom: '8px', fontSize: '0.9rem', borderBottom: '1px solid var(--border-color)', paddingBottom: '4px' }}>
                        Mama Derecha
                      </div>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', fontSize: '0.82rem' }}>
                        <div><strong>Piel:</strong> {consulta.examen_mamario?.mama_derecha?.piel || 'Normal'}</div>
                        <div><strong>Pezón:</strong> {consulta.examen_mamario?.mama_derecha?.pezon || 'Normal'}</div>
                        <div><strong>Simetría:</strong> {consulta.examen_mamario?.mama_derecha?.simetria || 'Simétrica'}</div>
                        {consulta.examen_mamario?.mama_derecha?.observacion_adicional && (
                          <div style={{ marginTop: '6px', padding: '6px', background: 'var(--bg-elevated)', borderRadius: '4px' }}>
                            <span style={{ color: 'var(--text-secondary)', display: 'block', fontSize: '0.75rem', fontWeight: 600 }}>Observación:</span>
                            {consulta.examen_mamario.mama_derecha.observacion_adicional}
                          </div>
                        )}
                      </div>
                    </div>
                    {/* Mama Izquierda */}
                    <div style={{ padding: '12px', background: 'var(--surface)', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)' }}>
                      <div style={{ fontWeight: 700, color: 'var(--primary)', marginBottom: '8px', fontSize: '0.9rem', borderBottom: '1px solid var(--border-color)', paddingBottom: '4px' }}>
                        Mama Izquierda
                      </div>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', fontSize: '0.82rem' }}>
                        <div><strong>Piel:</strong> {consulta.examen_mamario?.mama_izquierda?.piel || 'Normal'}</div>
                        <div><strong>Pezón:</strong> {consulta.examen_mamario?.mama_izquierda?.pezon || 'Normal'}</div>
                        <div><strong>Simetría:</strong> {consulta.examen_mamario?.mama_izquierda?.simetria || 'Simétrica'}</div>
                        {consulta.examen_mamario?.mama_izquierda?.observacion_adicional && (
                          <div style={{ marginTop: '6px', padding: '6px', background: 'var(--bg-elevated)', borderRadius: '4px' }}>
                            <span style={{ color: 'var(--text-secondary)', display: 'block', fontSize: '0.75rem', fontWeight: 600 }}>Observación:</span>
                            {consulta.examen_mamario.mama_izquierda.observacion_adicional}
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                </Card>
              )}

              {consulta.estudios_complementarios && (
                <Card title="Estudios Complementarios y Exámenes Especiales">
                  {consulta.estudios_complementarios?.modalidades?.length > 0 && (
                    <div style={{ marginBottom: '12px' }}>
                      <span style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-secondary)', textTransform: 'uppercase', display: 'block', marginBottom: '6px' }}>
                        Modalidades Evaluadas:
                      </span>
                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                        {consulta.estudios_complementarios.modalidades.map((m: string) => (
                          <span key={m} style={{
                            padding: '3px 10px', borderRadius: '12px',
                            background: 'rgba(56, 189, 248, 0.12)', border: '1px solid rgba(56, 189, 248, 0.3)',
                            color: 'var(--primary)', fontSize: '0.75rem', fontWeight: 600,
                          }}>
                            ✓ {m}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  {consulta.estudios_complementarios?.fecha_estudios && (
                    <div style={{ marginBottom: '10px' }}>
                      <DataField label="Fecha de Estudios" value={consulta.estudios_complementarios.fecha_estudios} />
                    </div>
                  )}

                  <div style={{ marginTop: '8px' }}>
                    <DataField
                      label="Descripción de los Hallazgos"
                      value={consulta.estudios_complementarios?.descripcion_hallazgos || 'Sin descripción registrada'}
                    />
                  </div>
                </Card>
              )}
            </div>
          )}
        </div>
      )}

      {/* Diagnósticos y Plan de Manejo */}
      <div className={esMastologia ? undefined : 'hce-grid-split'} style={esMastologia ? {
        display: 'grid',
        gridTemplateColumns: '1fr',
        gap: '20px',
        marginTop: '20px'
      } : { marginTop: '20px' }}>
        {!esMastologia && (
          <Card title="Diagnósticos CIE-10">
            {consulta.diagnosticos && consulta.diagnosticos.length > 0 ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {consulta.diagnosticos.map((d: any, idx: number) => (
                  <div key={idx} style={{
                    padding: '8px 10px',
                    borderRadius: 'var(--radius-md)',
                    background: idx === 0 ? 'var(--primary-light)' : 'var(--bg-elevated)',
                    border: idx === 0 ? '1px solid var(--primary)' : '1px solid var(--border-color)',
                    fontSize: '0.85rem'
                  }}>
                    <strong style={{ color: 'var(--primary)' }}>{d.codigo}</strong> — {d.descripcion}
                    {idx === 0 && <span style={{ marginLeft: '6px', fontSize: '0.7rem', color: 'var(--primary)', fontWeight: 700 }}>(Principal)</span>}
                  </div>
                ))}
              </div>
            ) : (
              <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>No hay diagnósticos registrados.</p>
            )}
          </Card>
        )}

        <Card title="Plan Terapéutico y Citas">
          <DataField label="Indicaciones y Conducta a Seguir" value={consulta.plan_manejo || '—'} />
          <div style={{ marginTop: '12px', borderTop: '1px solid var(--border-color)', paddingTop: '10px' }}>
            <DataField label="Próximo Control" value={consulta.proxima_cita_dias ? `En ${consulta.proxima_cita_dias} días` : 'Según evolución / Al término de exámenes'} />
          </div>
        </Card>
      </div>

      {/* ADJUNTOS DE IMAGENOLOGÍA E IMÁGENES */}
      <div style={{ marginTop: '20px' }}>
        <Card title={`Imágenes y Adjuntos (${adjuntos.filter(a => a.activo).length})`}>
          <AdjuntosUploader
            idConsulta={idConsulta || ''}
            especialidad={consulta?.especialidad || ''}
            onAdjuntoSubido={() => cargarAdjuntos()}
            soloLectura={consulta?.informe_firmado}
          />
          <div style={{ marginTop: '16px' }}>
            <AdjuntosGrid
              adjuntos={adjuntos}
              soloLectura={consulta?.informe_firmado}
              onActualizar={cargarAdjuntos}
            />
          </div>
        </Card>
      </div>

      {/* FIRMAR Y GENERAR INFORME */}
      <div style={{ marginTop: '30px' }}>
        <Card title="Cierre Clínico y Firma Digital del Informe">
          {consulta.informe_firmado ? (
            <div>
              <div style={{
                display: 'flex', gap: '8px', alignItems: 'center',
                padding: '12px 16px', borderRadius: 'var(--radius-md)',
                background: 'var(--success-light)', border: '1px solid var(--success)',
                color: 'var(--success)', fontWeight: 700, marginBottom: '16px'
              }}>
                <CheckCircle size={18} />
                Informe médico firmado digitalmente y cerrado. Ya no puede ser editado.
              </div>
              <h4 style={lbl}>Informe Médico Generado Definitivo:</h4>
              <div style={{
                whiteSpace: 'pre-wrap', fontFamily: 'monospace', fontSize: '0.9rem',
                padding: '16px', background: 'var(--bg-elevated)', borderRadius: 'var(--radius-md)',
                border: '1px solid var(--border-color)', color: 'var(--text-primary)'
              }}>
                {consulta.informe_generado}
              </div>
            </div>
          ) : (
            <div>
              <div style={{
                display: 'flex', gap: '8px', alignItems: 'center',
                padding: '12px 16px', borderRadius: 'var(--radius-md)',
                background: 'var(--warning-light)', border: '1px solid var(--warning)',
                color: 'var(--warning)', fontSize: '0.85rem', marginBottom: '16px'
              }}>
                <AlertTriangle size={18} />
                Esta consulta se encuentra en estado borrador. Por favor revise el texto del informe médico final y firme digitalmente para cerrarla de manera irreversible.
              </div>
              <div style={{ marginBottom: '14px' }}>
                <label style={lbl}>Texto del Informe Final</label>
                <textarea
                  value={informeFinalText}
                  onChange={(e) => setInformeFinalText(e.target.value)}
                  rows={8}
                  style={{
                    width: '100%', padding: '12px', borderRadius: 'var(--radius-md)',
                    border: '1px solid var(--border-color)', background: 'var(--bg-elevated)',
                    color: 'var(--text-primary)', fontSize: '0.9rem', resize: 'vertical',
                    fontFamily: 'monospace'
                  }}
                />
              </div>
              <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
                <Button
                  onClick={handleFirmar}
                  loading={firmando}
                  disabled={firmando || !informeFinalText.trim()}
                  style={{ background: 'var(--success)', display: 'flex', alignItems: 'center', gap: '6px' }}
                >
                  <Lock size={16} /> Firmar y Cerrar Consulta
                </Button>
              </div>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
};

const lbl: React.CSSProperties = {
  display: 'block',
  fontSize: '0.72rem',
  fontWeight: 700,
  color: 'var(--text-secondary)',
  marginBottom: '6px',
  textTransform: 'uppercase',
  letterSpacing: '0.04em',
};

const DataField: React.FC<{ label: string; value: string }> = ({ label, value }) => (
  <div style={{ marginBottom: '10px' }}>
    <label style={lbl}>{label}</label>
    <div style={{ fontWeight: 600, color: 'var(--text-primary)', fontSize: '0.92rem', whiteSpace: 'pre-wrap' }}>{value}</div>
  </div>
);
