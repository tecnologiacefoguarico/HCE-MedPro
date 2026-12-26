// frontend/src/pages/PacienteDetallePage.tsx
// Vista detallada de paciente con timeline de consultas y estudios

import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Card, Button } from '../components/ui';
import { Calendar, Activity, Syringe, Image, Phone, Mail, MapPin, User, Hash, ClipboardList, ChevronRight, Stethoscope, AlertTriangle, FileDown } from 'lucide-react';
import type { Paciente } from '../types';
import {
  obtenerPaciente,
  listarConsultasMastologia,
  listarConsultasCirugia,
  listarConsultasGinecologia,
  listarEstudiosPACS,
  obtenerViewerUrl,
  obtenerReportePacienteUrl,
} from '../services/api';

interface TimelineItem {
  id: string;
  fecha: string;
  tipo: 'consulta_mastologia' | 'consulta_cirugia' | 'consulta_ginecologia' | 'estudio_dicom';
  titulo: string;
  descripcion: string;
  enfermedad_actual?: string;
  icon: React.ReactNode;
  color: string;
  data?: any;
}

export const PacienteDetallePage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [paciente, setPaciente] = useState<Paciente | null>(null);
  const [consultas, setConsultas] = useState<any[]>([]);
  const [estudios, setEstudios] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [errorGlobal, setErrorGlobal] = useState('');
  const [filtro, setFiltro] = useState<'todas' | 'mastologia' | 'cirugia' | 'ginecologia' | 'pacs'>('todas');
  const [pdfDesde, setPdfDesde] = useState('');
  const [pdfHasta, setPdfHasta] = useState('');
  const [soloFirmadosPdf, setSoloFirmadosPdf] = useState(false);

  const handleDescargarExpedientePDF = () => {
    if (!id) return;
    const url = obtenerReportePacienteUrl(id, {
      especialidad: filtro,
      desde: pdfDesde || undefined,
      hasta: pdfHasta || undefined,
      incluirBorradores: !soloFirmadosPdf,
    });
    window.open(url, '_blank');
  };

  const cargarDatos = useCallback(async () => {
    if (!id) return;
    setLoading(true);
    setErrorGlobal('');
    try {
      // 1. Cargar paciente
      const pacData = await obtenerPaciente(id);
      const pacMapped: Paciente = {
        id_paciente: pacData.id as string,
        nro_expediente: pacData.nro_expediente as string,
        cedula_identidad: pacData.cedula_identidad as string,
        tipo_documento: pacData.tipo_documento as any,
        nombres: pacData.nombres as string,
        apellidos: pacData.apellidos as string,
        fecha_nacimiento: pacData.fecha_nacimiento as string,
        sexo: pacData.sexo as any,
        direccion: (pacData.direccion as string) || '',
        estado_civil: (pacData.estado_civil as string) || '',
        telefono: (pacData.telefono as string) || '',
        telefono_alt: (pacData.telefono_alt as string) || '',
        correo: (pacData.correo as string) || '',
        ocupacion: (pacData.ocupacion as string) || '',
        grupo_sanguineo: (pacData.grupo_sanguineo as any) || 'N/A',
        eps: (pacData.eps as string) || '',
        regimen: pacData.regimen as any,
        fecha_registro: (pacData.created_at as string) || '',
        activo: pacData.activo as boolean,
        observaciones_generales: (pacData.observaciones as string) || '',
      };
      setPaciente(pacMapped);

      // 2. Cargar consultas de especialidad en paralelo
      const [consMast, consCir, consGine] = await Promise.all([
        listarConsultasMastologia(id).catch(err => {
          console.error("Error cargando consultas de mastología:", err);
          return [];
        }),
        listarConsultasCirugia(id).catch(err => {
          console.error("Error cargando consultas de cirugía:", err);
          return [];
        }),
        listarConsultasGinecologia(id).catch(err => {
          console.error("Error cargando consultas de ginecología:", err);
          return [];
        })
      ]);

      const allConsultas = [
        ...consMast.map((c: any) => ({ ...c, especialidad: 'Mastologia' })),
        ...consCir.map((c: any) => ({ ...c, especialidad: 'Cirugia General' })),
        ...consGine.map((c: any) => ({ ...c, especialidad: 'Ginecologia y Obstetricia' }))
      ];
      setConsultas(allConsultas);

      // 3. Cargar estudios de PACS usando la cédula
      try {
        const pacsData = await listarEstudiosPACS(pacMapped.cedula_identidad);
        // Formatear estudios PACS
        const allEstudios = pacsData.estudios || [];
        setEstudios(allEstudios);
      } catch (pacsErr) {
        console.error("Error cargando estudios desde PACS:", pacsErr);
        setEstudios([]);
      }

    } catch (err: any) {
      console.error('Error cargando datos completos del paciente:', err);
      setErrorGlobal(err.message || 'Error al obtener el expediente del paciente');
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => { cargarDatos(); }, [cargarDatos]);


  const calcularEdad = (fechaNac: string) => {
    const hoy = new Date();
    const nac = new Date(fechaNac);
    let edad = hoy.getFullYear() - nac.getFullYear();
    const mes = hoy.getMonth() - nac.getMonth();
    if (mes < 0 || (mes === 0 && hoy.getDate() < nac.getDate())) edad--;
    return edad;
  };

  const antecedentesOncologicos = React.useMemo(() => {
    const consultasMast = consultas.filter(c => c.especialidad === 'Mastologia');
    const conCaMama = consultasMast.find(c => c.cancer_mama_familiar === true);
    const conCaOtros = consultasMast.find(c => c.cancer_ovario_pancreas_prostata_familiar === true);
    if (!conCaMama && !conCaOtros) return null;
    return {
      cancerMama: conCaMama ? (conCaMama.parentesco_edad_cancer_mama || 'Positivo') : null,
      cancerOtros: !!conCaOtros
    };
  }, [consultas]);

  const resumenMastologia = React.useMemo(() => {
    const consultasMast = consultas.filter(c => c.especialidad === 'Mastologia');
    if (!consultasMast.length) return null;
    const masReciente = consultasMast[0];
    return {
      biradsDer: masReciente.birads_derecha,
      biradsIzq: masReciente.birads_izquierda,
      estadioClinico: masReciente.estadio_clinico,
      ecoMamario: masReciente.eco_mamario,
      mamografia: masReciente.mamografia,
      fecha: masReciente.fecha_consulta,
    };
  }, [consultas]);

  const timeline: TimelineItem[] = React.useMemo(() => {
    const items: TimelineItem[] = [];

    consultas.forEach(c => {
      const esp = c.especialidad;
      let tipo: TimelineItem['tipo'];
      let titulo: string;
      let icon: React.ReactNode;
      let color: string;
      if (esp === 'Mastologia') {
        tipo = 'consulta_mastologia';
        titulo = `Consulta Mastología - ${c.tipo_consulta}`;
        icon = <Activity size={18} />;
        color = '#8b5cf6';
      } else if (esp === 'Cirugia General') {
        tipo = 'consulta_cirugia';
        titulo = `Cirugía General - ${c.tipo_consulta}`;
        icon = <Syringe size={18} />;
        color = '#ec4899';
      } else {
        tipo = 'consulta_ginecologia';
        titulo = `Ginecología y Obstetricia - ${c.tipo_consulta}`;
        icon = <Stethoscope size={18} />;
        color = '#f97316';
      }
      items.push({
        id: c.id,
        fecha: c.fecha_consulta,
        tipo,
        titulo,
        descripcion: c.motivo_consulta,
        enfermedad_actual: c.enfermedad_actual,
        icon,
        color,
        data: c,
      });
    });

    estudios.forEach(e => {
      // Intentar formatear fecha YYYYMMDD a ISO
      let fStr = `${e.study_date || ''}`;
      if (fStr.length === 8) {
        fStr = `${fStr.slice(0, 4)}-${fStr.slice(4, 6)}-${fStr.slice(6, 8)}T00:00:00Z`;
      } else {
        fStr = new Date().toISOString();
      }

      items.push({
        id: e.orthanc_study_id,
        fecha: fStr,
        tipo: 'estudio_dicom',
        titulo: `${e.modalities || 'DICOM'} - ${e.study_description || 'Estudio PACS'}`,
        descripcion: 'Estudio DICOM disponible para diagnóstico',
        icon: <Image size={18} />,
        color: '#14b8a6',
        data: e,
      });
    });

    return items.sort((a, b) => new Date(b.fecha).getTime() - new Date(a.fecha).getTime());
  }, [consultas, estudios]);

  const timelineFiltrado = filtro === 'todas' 
    ? timeline 
    : timeline.filter(t => t.tipo.includes(filtro));

  const handleVerEstudioOHIF = async (orthancStudyId: string) => {
    try {
      const resp = await obtenerViewerUrl(orthancStudyId);
      if (resp?.ohif_url) {
        window.open(resp.ohif_url, '_blank');
      } else {
        alert("No se pudo obtener la URL de visualización del PACS");
      }
    } catch (err: any) {
      console.error("Error abriendo estudio PACS:", err);
      alert(`Error al conectar con PACS: ${err.message || 'Servicio no disponible'}`);
    }
  };

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: '60px', color: 'var(--text-secondary)' }}>
        <div className="spinner" style={{ margin: '0 auto 16px' }} />
        Cargando datos del paciente...
      </div>
    );
  }

  if (errorGlobal || !paciente) {
    return (
      <Card>
        <div style={{ textAlign: 'center', padding: '40px', color: 'var(--text-secondary)' }}>
          <User size={48} style={{ opacity: 0.3, marginBottom: '12px' }} />
          <p>{errorGlobal || 'Paciente no encontrado'}</p>
          <Button variant="ghost" onClick={() => navigate('/pacientes')} style={{ marginTop: '12px' }}>
            Volver a pacientes
          </Button>
        </div>
      </Card>
    );
  }

  const edad = calcularEdad(paciente.fecha_nacimiento);

  return (
    <div style={{ maxWidth: 1100, margin: '0 auto' }}>
      {/* Header del Paciente */}
      <Card bodyStyle={{ padding: '24px' }}>
        <div className="hce-patient-header-flex">
          <div style={{
            width: '80px',
            height: '80px',
            borderRadius: '50%',
            background: 'linear-gradient(135deg, var(--primary), var(--accent))',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: 'white',
            fontWeight: 800,
            fontSize: '1.8rem',
            flexShrink: 0,
          }}>
            {paciente.nombres.charAt(0)}{paciente.apellidos.charAt(0)}
          </div>
          <div style={{ flex: 1, width: '100%' }}>
            <div className="hce-toolbar-wrap" style={{ alignItems: 'flex-start' }}>
              <div>
                <h1 style={{ fontSize: '1.5rem', fontWeight: 800, marginBottom: '4px' }}>
                  {paciente.apellidos}, {paciente.nombres}
                </h1>
                <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap', marginTop: '8px' }}>
                  <Badge icon={<Hash size={12} />} label={paciente.tipo_documento} value={paciente.cedula_identidad} />
                  <Badge icon={<ClipboardList size={12} />} label="Expediente" value={paciente.nro_expediente} />
                  <Badge icon={<User size={12} />} label="Edad" value={`${edad} años`} />
                  <Badge icon={<Activity size={12} />} label="RH" value={paciente.grupo_sanguineo || 'N/A'} />
                </div>
              </div>
              <div className="hce-patient-actions">
                <Button variant="secondary" size="sm" onClick={() => navigate('/pacientes')}>
                  Volver
                </Button>
                <Button size="sm" onClick={() => navigate(`/pacientes/${id}/mastologia`)} style={{ background: 'var(--primary)' }}>
                  + Mastología
                </Button>
                <Button size="sm" onClick={() => navigate(`/pacientes/${id}/cirugia`)} style={{ background: 'var(--accent)' }}>
                  + Cirugía
                </Button>
                <Button size="sm" onClick={() => navigate(`/pacientes/${id}/ginecologia`)} style={{ background: '#f97316' }}>
                  + Ginecología
                </Button>
              </div>
            </div>
          </div>
        </div>

        {/* Información adicional */}
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
          gap: '16px',
          marginTop: '20px',
          paddingTop: '20px',
          borderTop: '1px solid var(--border-color)',
        }}>
          <InfoItem icon={<MapPin size={16} />} label="Dirección" value={paciente.direccion || '—'} />
          <InfoItem icon={<Phone size={16} />} label="Teléfono" value={paciente.telefono || '\u2014'} />
          {paciente.telefono_alt && <InfoItem icon={<Phone size={16} />} label="Tel. Alt." value={paciente.telefono_alt} />}
          {paciente.correo && <InfoItem icon={<Mail size={16} />} label="Correo" value={paciente.correo} />}
          <InfoItem icon={<ClipboardList size={16} />} label="Ocupación" value={paciente.ocupacion || 'N/A'} />
          <InfoItem label="Estado Civil" value={paciente.estado_civil || 'N/A'} />
          <InfoItem label="EPS" value={paciente.eps || 'N/A'} />
          <InfoItem label="Régimen" value={paciente.regimen} />
        </div>

        {paciente.observaciones_generales && (
          <div style={{
            marginTop: '16px',
            padding: '12px',
            borderRadius: 'var(--radius-md)',
            background: 'var(--warning-light)',
            border: '1px solid var(--warning)',
            fontSize: '0.85rem',
          }}>
            <strong>⚑ Observaciones:</strong> {paciente.observaciones_generales}
          </div>
        )}

        {antecedentesOncologicos && (
          <div style={{
            marginTop: '16px',
            padding: '12px 16px',
            borderRadius: 'var(--radius-md)',
            background: 'rgba(239, 68, 68, 0.08)',
            border: '1px solid rgba(239, 68, 68, 0.3)',
            fontSize: '0.85rem',
            color: '#b91c1c',
            display: 'flex',
            alignItems: 'flex-start',
            gap: '10px'
          }}>
            <AlertTriangle size={20} style={{ flexShrink: 0, marginTop: '2px', color: '#dc2626' }} />
            <div>
              <strong style={{ color: '#991b1b', fontSize: '0.9rem' }}>Alerta de Riesgo Oncológico Familiar (Mastología):</strong>
              <div style={{ display: 'flex', gap: '16px', flexWrap: 'wrap', marginTop: '4px', color: '#7f1d1d' }}>
                {antecedentesOncologicos.cancerMama && (
                  <span>• Cáncer de mama directo (1.º/2.º grado): <strong>{antecedentesOncologicos.cancerMama}</strong></span>
                )}
                {antecedentesOncologicos.cancerOtros && (
                  <span>• Cáncer de ovario, páncreas o próstata en la familia</span>
                )}
              </div>
            </div>
          </div>
        )}

        {resumenMastologia && (
          <div style={{
            marginTop: '12px',
            padding: '12px 16px',
            borderRadius: 'var(--radius-md)',
            background: 'rgba(139, 92, 246, 0.08)',
            border: '1px solid rgba(139, 92, 246, 0.25)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            flexWrap: 'wrap',
            gap: '12px',
            fontSize: '0.85rem'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
              <Activity size={18} style={{ color: '#8b5cf6' }} />
              <span style={{ fontWeight: 700, color: 'var(--text-primary)' }}>Último Estado Mastológico:</span>
              {(resumenMastologia.biradsDer || resumenMastologia.biradsIzq) && (
                <span style={{
                  padding: '2px 8px',
                  borderRadius: '4px',
                  background: 'var(--primary)',
                  color: 'white',
                  fontWeight: 700,
                  fontSize: '0.8rem'
                }}>
                  BI-RADS: Der {resumenMastologia.biradsDer || '—'} | Izq {resumenMastologia.biradsIzq || '—'}
                </span>
              )}
              {resumenMastologia.estadioClinico && (
                <span style={{
                  padding: '2px 8px',
                  borderRadius: '4px',
                  background: 'var(--primary-light)',
                  color: 'var(--primary)',
                  fontWeight: 700,
                  fontSize: '0.8rem'
                }}>
                  Estadio {resumenMastologia.estadioClinico}
                </span>
              )}
            </div>
            <div style={{ display: 'flex', gap: '12px', color: 'var(--text-secondary)', fontSize: '0.8rem', flexWrap: 'wrap' }}>
              {resumenMastologia.ecoMamario && <span>🩺 Eco Mamario registrado</span>}
              {resumenMastologia.mamografia && <span>📷 Mamografía registrada</span>}
            </div>
          </div>
        )}
      </Card>

      {/* Filtros de Timeline + Descarga Expediente PDF */}
      <div className="hce-toolbar-wrap" style={{ marginTop: '24px', marginBottom: '12px' }}>
        <div className="hce-filter-bar">
          <Button
            variant={filtro === 'todas' ? 'primary' : 'ghost'}
            size="sm"
            onClick={() => setFiltro('todas')}
          >Todos</Button>
          <Button
            variant={filtro === 'mastologia' ? 'primary' : 'ghost'}
            size="sm"
            onClick={() => setFiltro('mastologia')}
          >Mastología</Button>
          <Button
            variant={filtro === 'cirugia' ? 'primary' : 'ghost'}
            size="sm"
            onClick={() => setFiltro('cirugia')}
          >Cirugía</Button>
          <Button
            variant={filtro === 'ginecologia' ? 'primary' : 'ghost'}
            size="sm"
            onClick={() => setFiltro('ginecologia')}
          >Ginecología</Button>
          <Button
            variant={filtro === 'pacs' ? 'primary' : 'ghost'}
            size="sm"
            onClick={() => setFiltro('pacs')}
          >Imágenes</Button>
        </div>

        <div className="hce-filter-bar" style={{ alignItems: 'center' }}>
          <input
            type="date"
            value={pdfDesde}
            onChange={(e) => setPdfDesde(e.target.value)}
            title="Fecha desde (PDF)"
            style={{
              padding: '5px 8px',
              borderRadius: '6px',
              border: '1px solid var(--border-color)',
              background: 'var(--surface)',
              color: 'var(--text-primary)',
              fontSize: '0.78rem',
            }}
          />
          <input
            type="date"
            value={pdfHasta}
            onChange={(e) => setPdfHasta(e.target.value)}
            title="Fecha hasta (PDF)"
            style={{
              padding: '5px 8px',
              borderRadius: '6px',
              border: '1px solid var(--border-color)',
              background: 'var(--surface)',
              color: 'var(--text-primary)',
              fontSize: '0.78rem',
            }}
          />
          <label style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', fontSize: '0.78rem', color: 'var(--text-secondary)', cursor: 'pointer' }}>
            <input
              type="checkbox"
              checked={soloFirmadosPdf}
              onChange={(e) => setSoloFirmadosPdf(e.target.checked)}
            />
            Solo firmados
          </label>
          <Button
            variant="secondary"
            size="sm"
            leftIcon={<FileDown size={15} />}
            onClick={handleDescargarExpedientePDF}
          >
            Expediente PDF
          </Button>
        </div>
      </div>

      {/* Timeline */}
      <div style={{ position: 'relative', paddingLeft: '24px' }}>
        <div style={{
          position: 'absolute',
          left: '8px',
          top: 0,
          bottom: 0,
          width: '2px',
          background: 'var(--border-color)',
        }} />
        {timelineFiltrado.map((item, idx) => (
          <div key={item.id} style={{
            position: 'relative',
            marginBottom: '20px',
            animation: `fadeIn 0.3s ease-out ${idx * 0.1}s both`,
          }}>
            {/* Punto en la línea */}
            <div style={{
              position: 'absolute',
              left: '-20px',
              top: '16px',
              width: '18px',
              height: '18px',
              borderRadius: '50%',
              background: item.color,
              border: '3px solid var(--bg-app)',
              transform: 'translateX(-50%)',
            }} />
            {/* Tarjeta */}
            <Card bodyStyle={{ padding: '16px' }}>
              <div style={{ display: 'flex', gap: '12px', alignItems: 'flex-start' }}>
                <div style={{
                  padding: '8px',
                  borderRadius: '8px',
                  background: `${item.color}20`,
                  color: item.color,
                  display: 'flex',
                }}>
                  {item.icon}
                </div>
                <div style={{ flex: 1 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                    <h3 style={{ fontWeight: 700, fontSize: '1rem' }}>{item.titulo}</h3>
                    <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                      {new Date(item.fecha).toLocaleDateString('es-CO', {
                        year: 'numeric',
                        month: 'short',
                        day: 'numeric',
                        hour: '2-digit',
                        minute: '2-digit',
                      })}
                    </span>
                  </div>
                  <div style={{ marginTop: '4px' }}>
                    <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', margin: 0 }}>
                      <strong style={{ color: 'var(--text-primary)' }}>Motivo:</strong> {item.descripcion}
                    </p>
                    {item.enfermedad_actual && (
                      <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', margin: '4px 0 0 0' }}>
                        <strong style={{ color: 'var(--text-primary)' }}>Enfermedad Actual:</strong> {item.enfermedad_actual}
                      </p>
                    )}
                  </div>
                  
                  {item.tipo === 'consulta_mastologia' && (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginTop: '10px' }}>
                      <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', alignItems: 'center' }}>
                        {item.data?.birads_derecha && (
                          <div style={{
                            fontSize: '0.8rem',
                            padding: '4px 10px',
                            borderRadius: '6px',
                            background: 'var(--primary-light)',
                            color: 'var(--primary)',
                            fontWeight: 700,
                          }}>
                            BI-RADS: Der {item.data.birads_derecha} | Izq {item.data.birads_izquierda || 'N/A'}
                          </div>
                        )}

                        {item.data?.estadio_clinico && (
                          <div style={{
                            fontSize: '0.8rem',
                            padding: '4px 10px',
                            borderRadius: '6px',
                            background: 'rgba(139, 92, 246, 0.15)',
                            color: '#7c3aed',
                            fontWeight: 700,
                          }}>
                            TNM: Estadio {item.data.estadio_clinico}
                          </div>
                        )}

                        {item.data?.cancer_mama_familiar === true && (
                          <div style={{
                            fontSize: '0.78rem',
                            padding: '3px 8px',
                            borderRadius: '6px',
                            background: '#fef2f2',
                            color: '#b91c1c',
                            border: '1px solid #fecaca',
                            fontWeight: 600,
                          }}>
                            ⚠️ Ant. Fam. Ca. Mama {item.data.parentesco_edad_cancer_mama ? `(${item.data.parentesco_edad_cancer_mama})` : ''}
                          </div>
                        )}

                        {item.data?.cancer_ovario_pancreas_prostata_familiar === true && (
                          <div style={{
                            fontSize: '0.78rem',
                            padding: '3px 8px',
                            borderRadius: '6px',
                            background: '#fff7ed',
                            color: '#c2410c',
                            border: '1px solid #ffedd5',
                            fontWeight: 600,
                          }}>
                            ⚠️ Ant. Fam. Ca. Ovario/Páncreas/Próstata
                          </div>
                        )}

                        {item.data?.eco_mamario && (
                          <div style={{
                            fontSize: '0.78rem',
                            padding: '3px 8px',
                            borderRadius: '6px',
                            background: 'rgba(20, 184, 166, 0.12)',
                            color: '#0d9488',
                            border: '1px solid rgba(20, 184, 166, 0.25)',
                            fontWeight: 600,
                          }} title={item.data.eco_mamario}>
                            🩺 Eco Mamario
                          </div>
                        )}

                        {item.data?.mamografia && (
                          <div style={{
                            fontSize: '0.78rem',
                            padding: '3px 8px',
                            borderRadius: '6px',
                            background: 'rgba(59, 130, 246, 0.12)',
                            color: '#2563eb',
                            border: '1px solid rgba(59, 130, 246, 0.25)',
                            fontWeight: 600,
                          }} title={item.data.mamografia}>
                            📷 Mamografía
                          </div>
                        )}

                        {(item.data?.mastograma_data?.mama_derecha?.observacion_adicional || item.data?.mastograma_data?.mama_izquierda?.observacion_adicional) && (
                          <div style={{
                            fontSize: '0.78rem',
                            padding: '3px 8px',
                            borderRadius: '6px',
                            background: 'rgba(139, 92, 246, 0.12)',
                            color: '#8b5cf6',
                            border: '1px solid rgba(139, 92, 246, 0.25)',
                            fontWeight: 600,
                          }}>
                            👁️ Obs. Mastograma
                          </div>
                        )}
                      </div>

                      {item.data?.nota_adicional_birads && (
                        <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', fontStyle: 'italic' }}>
                          <strong>Nota BI-RADS:</strong> {item.data.nota_adicional_birads}
                        </div>
                      )}

                      <div style={{ marginTop: '2px' }}>
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={() => navigate(`/pacientes/${id}/consultas/mastologia/${item.id}`)}
                        >
                          Ver Consulta <ChevronRight size={14} style={{ marginLeft: '4px' }} />
                        </Button>
                      </div>
                    </div>
                  )}

                  {item.tipo === 'consulta_cirugia' && (
                    <div style={{ display: 'flex', gap: '8px', alignItems: 'center', marginTop: '8px' }}>
                      {item.data?.asa && (
                        <div style={{
                          fontSize: '0.8rem',
                          padding: '4px 10px',
                          borderRadius: '6px',
                          background: 'var(--accent-light)',
                          color: 'var(--accent)',
                          fontWeight: 600,
                        }}>
                          {item.data.asa}
                        </div>
                      )}

                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() => navigate(`/pacientes/${id}/consultas/cirugia/${item.id}`)}
                      >
                        Ver Consulta <ChevronRight size={14} style={{ marginLeft: '4px' }} />
                      </Button>
                    </div>
                  )}

                  {item.tipo === 'consulta_ginecologia' && (
                    <div style={{ display: 'flex', gap: '8px', alignItems: 'center', marginTop: '8px' }}>
                      {item.data?.orads_mr_score && (
                        <div style={{
                          fontSize: '0.8rem',
                          padding: '4px 10px',
                          borderRadius: '6px',
                          background: '#f9731620',
                          color: '#f97316',
                          fontWeight: 600,
                        }}>
                          O-RADS: {item.data.orads_mr_score}
                        </div>
                      )}

                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() => navigate(`/pacientes/${id}/consultas/ginecologia/${item.id}`)}
                      >
                        Ver Consulta <ChevronRight size={14} style={{ marginLeft: '4px' }} />
                      </Button>
                    </div>
                  )}

                  {item.tipo === 'estudio_dicom' && (
                    <Button
                      size="sm"
                      variant="secondary"
                      style={{ marginTop: '8px' }}
                      onClick={() => handleVerEstudioOHIF(item.id)}
                    >
                      <Image size={14} style={{ marginRight: '6px' }} />
                      Ver en OHIF
                    </Button>
                  )}
                </div>
              </div>
            </Card>
          </div>
        ))}
      </div>

      {timelineFiltrado.length === 0 && (
        <div style={{ textAlign: 'center', padding: '40px', color: 'var(--text-secondary)' }}>
          <Calendar size={48} style={{ opacity: 0.3, marginBottom: '12px' }} />
          <p>No hay registros en este filtro</p>
        </div>
      )}
    </div>
  );
};

const Badge: React.FC<{ icon?: React.ReactNode; label: string; value: string }> = ({ icon, value }) => (
  <span style={{
    display: 'inline-flex',
    alignItems: 'center',
    gap: '4px',
    padding: '4px 8px',
    borderRadius: '6px',
    background: 'var(--bg-elevated)',
    fontSize: '0.75rem',
    fontWeight: 600,
    color: 'var(--text-secondary)',
  }}>
    {icon}
    <strong style={{ color: 'var(--text-primary)' }}>{value}</strong>
  </span>
);

const InfoItem: React.FC<{ icon?: React.ReactNode; label: string; value: string }> = ({ icon, label, value }) => (
  <div>
    <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginBottom: '4px', display: 'flex', alignItems: 'center', gap: '4px' }}>
      {icon}
      {label}
    </div>
    <div style={{ fontWeight: 600, color: 'var(--text-primary)' }}>{value}</div>
  </div>
);